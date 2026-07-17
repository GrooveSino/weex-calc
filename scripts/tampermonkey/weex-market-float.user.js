// ==UserScript==
// @name         WEEX Market Float
// @namespace    https://www.weex.com/
// @version      0.1.0
// @description  Floating panel showing current symbol and price
// @match        https://www.weex.com/futures*
// @match        https://www.weex.com/futures/*
// @match        https://www.weex.com/transac/*
// @grant        GM_xmlhttpRequest
// @connect      host.docker.internal
// @run-at       document-idle
// ==/UserScript==

(() => {
	const CONFIG = {
		// Docker resolves this name to the host bridge gateway (172.17.0.1).
		endpoint: "http://host.docker.internal:9876/tick",
		statusEndpoint: "http://host.docker.internal:9876/status",
		sendIntervalMs: 250,
		statusIntervalMs: 3000,
		refreshIfNoChangeMs: 60 * 1000,
		refreshAfterUptimeMs: 12 * 60 * 60 * 1000,
		refreshCooldownMs: 5 * 60 * 1000,
	};
	const SYMBOL_SELECTOR = "span[class='font-bold text-[18px]']";
	const PRICE_SELECTOR = "div[class*='text-[18px]'][class*='tabular-nums']";
	const PANEL_ID = "weex-market-float";
	const STORAGE_KEY = "weex-market-float-enabled";
	const TAB_ID_KEY_PREFIX = "weex-market-float-tab-id";

	let enabled = localStorage.getItem(STORAGE_KEY) === "1";
	let lastPrice = null;
	let lastSendAt = 0;
	let lastStatus = "node: --";
	let lastError = null;
	let nodeOnline = false;
	let lastStatusOkAt = 0;
	let sentCount = 0;
	let lastStatusAt = 0;
	let lastObservedPrice = null;
	let lastPriceChangeAt = Date.now();
	let lastReloadAt = 0;
	const startAt = Date.now();
	let dragActive = false;
	let dragOffsetX = 0;
	let dragOffsetY = 0;

	function readSymbol() {
		const el = document.querySelector(SYMBOL_SELECTOR);
		return el ? el.textContent.trim() : "--";
	}

	function readPrice() {
		const el = document.querySelector(PRICE_SELECTOR);
		if (!el) return null;
		const raw = el.textContent.trim().replace(/,/g, "");
		const num = Number(raw);
		return Number.isFinite(num) ? num : null;
	}

	function ensureTabId() {
		// localStorage is shared by all WEEX tabs. Scope the sender identity by
		// symbol so BTC and ETH remain distinguishable in collector diagnostics.
		const symbol = readSymbol();
		const scope = symbol && symbol !== "--" ? symbol : "unknown";
		const tabIdKey = `${TAB_ID_KEY_PREFIX}-${scope}`;
		let tabId = localStorage.getItem(tabIdKey);
		if (tabId) return tabId;
		tabId = `tab-${Math.random().toString(16).slice(2)}-${Date.now()}`;
		localStorage.setItem(tabIdKey, tabId);
		return tabId;
	}

	function buildPanelContent(panel) {
		panel.innerHTML = `
      <div data-role="drag-handle" style="display:flex;align-items:center;justify-content:space-between;gap:8px;cursor:move;user-select:none;">
        <div style="font-weight:600;display:flex;align-items:center;gap:6px;">
          <span data-role="indicator" style="width:8px;height:8px;border-radius:50%;background:#6b7280;display:inline-block;"></span>
          WEEX DOM FEED
        </div>
        <button data-role="toggle" style="all:unset;cursor:pointer;padding:4px 8px;border-radius:6px;background:#2a2a2a;border:1px solid rgba(255,255,255,0.12);font-size:11px;">--</button>
      </div>
      <div style="margin-top:6px;display:grid;gap:4px;">
        <div style="font-size:11px;opacity:0.85;">数据库</div>
        <div data-role="endpoint" style="font-size:11px;opacity:0.75;">Endpoint: ${CONFIG.endpoint}</div>
      </div>
      <div data-role="payload" style="margin-top:8px;font-size:12px;">--</div>
      <div style="margin-top:6px;display:grid;grid-template-columns:1fr 1fr;gap:6px;font-size:11px;opacity:0.8;">
        <div data-role="stats">sent: 0</div>
        <div data-role="uptime" style="text-align:right;">uptime: --</div>
      </div>
      <div data-role="status" style="margin-top:4px;font-size:11px;opacity:0.85;">status: --</div>
    `;
		const button = panel.querySelector('[data-role="toggle"]');
		if (button) {
			button.addEventListener("click", () => {
				enabled = !enabled;
				localStorage.setItem(STORAGE_KEY, enabled ? "1" : "0");
				updateButton(panel);
			});
		}
		updateButton(panel);
	}

	function updateButton(panel) {
		const button = panel.querySelector('[data-role="toggle"]');
		if (!button) return;
		button.textContent = enabled ? "Stop storage" : "Start storage";
		button.style.background = enabled ? "#14532d" : "#2a2a2a";
		button.style.borderColor = enabled ? "rgba(34,197,94,0.4)" : "rgba(255,255,255,0.12)";
	}

	function ensurePanel() {
		let panel = document.getElementById(PANEL_ID);
		if (panel) return panel;
		panel = document.createElement("div");
		panel.id = PANEL_ID;
		panel.style.position = "fixed";
		panel.style.top = "12px";
		panel.style.left = "50%";
		panel.style.transform = "translateX(-50%)";
		panel.style.zIndex = "2147483647";
		panel.style.background = "rgb(18, 18, 18)";
		panel.style.color = "#e6e6e6";
		panel.style.border = "1px solid rgba(255, 255, 255, 0.08)";
		panel.style.borderRadius = "10px";
		panel.style.padding = "6px 10px";
		panel.style.fontSize = "12px";
		panel.style.fontFamily = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace";
		panel.style.boxShadow = "0 6px 20px rgba(0, 0, 0, 0.35)";
		panel.style.pointerEvents = "auto";
		buildPanelContent(panel);
		enableDrag(panel);
		document.documentElement.appendChild(panel);
		return panel;
	}

	function enableDrag(panel) {
		const handle = panel.querySelector('[data-role="drag-handle"]') || panel;
		const onMouseMove = (event) => {
			if (!dragActive) return;
			panel.style.left = `${event.clientX - dragOffsetX}px`;
			panel.style.top = `${event.clientY - dragOffsetY}px`;
		};
		const onMouseUp = () => {
			dragActive = false;
			document.removeEventListener("mousemove", onMouseMove);
			document.removeEventListener("mouseup", onMouseUp);
		};
		handle.addEventListener("mousedown", (event) => {
			if (event.button !== 0) return;
			const rect = panel.getBoundingClientRect();
			panel.style.left = `${rect.left}px`;
			panel.style.top = `${rect.top}px`;
			panel.style.transform = "none";
			dragOffsetX = event.clientX - rect.left;
			dragOffsetY = event.clientY - rect.top;
			dragActive = true;
			document.addEventListener("mousemove", onMouseMove);
			document.addEventListener("mouseup", onMouseUp);
		});
	}

	function updateStatus(panel, text, isError) {
		const statusEl = panel.querySelector('[data-role="status"]');
		if (!statusEl) return;
		statusEl.textContent = text;
		statusEl.style.color = isError ? "#f97316" : "#cbd5f5";
		const indicatorEl = panel.querySelector('[data-role="indicator"]');
		if (indicatorEl) {
			indicatorEl.style.background = isError
				? "#f97316"
				: (nodeOnline ? "#22c55e" : "#6b7280");
		}
	}

	function sendTick(symbol, price, tsMs) {
		if (!enabled) return;
		if (price === null || price <= 0) {
			return;
		}
		const now = Date.now();
		if (price === lastPrice && (now - lastSendAt) < 1000) {
			return;
		}
		lastPrice = price;
		lastSendAt = now;
		sentCount += 1;
		const payload = JSON.stringify({
			symbol,
			price,
			ts_ms: tsMs,
			tab_id: ensureTabId(),
			source: "tampermonkey",
		});
		GM_xmlhttpRequest({
			method: "POST",
			url: CONFIG.endpoint,
			data: payload,
			headers: { "Content-Type": "application/json" },
			onload: (resp) => {
				if (resp.status >= 200 && resp.status < 300) {
					lastError = null;
					return;
				}
				lastError = `http_${resp.status}`;
			},
			onerror: () => {
				lastError = "send_failed";
			},
			ontimeout: () => {
				lastError = "timeout";
			},
		});
	}

	function fetchStatus() {
		const now = Date.now();
		if (now - lastStatusAt < CONFIG.statusIntervalMs) return;
		lastStatusAt = now;
		GM_xmlhttpRequest({
			method: "GET",
			url: CONFIG.statusEndpoint,
				onload: (resp) => {
					try {
						if (resp.status < 200 || resp.status >= 300) {
							throw new Error("bad_status");
						}
						const data = JSON.parse(resp.responseText || "{}");
						if (data?.ok) {
							nodeOnline = true;
							lastStatusOkAt = Date.now();
							const written = data.stats?.written ?? 0;
							const total = data.stats?.totalRows;
							const totalText = total === null || total === undefined ? "--" : total;
							lastStatus = `node: online | written=${written} | total=${totalText}`;
							return;
						}
					} catch {
						// ignore
					}
				nodeOnline = false;
				lastStatus = "node: bad_response";
			},
			onerror: () => {
				nodeOnline = false;
				lastStatus = "node: offline";
			},
		});
	}

	function updatePanel() {
		const panel = ensurePanel();
		const symbol = readSymbol();
		const price = readPrice();
		const timestamp = Date.now();
		if (price !== null && price !== lastObservedPrice) {
			lastObservedPrice = price;
			lastPriceChangeAt = timestamp;
		}
		const utc8 = new Date(timestamp + 8 * 60 * 60 * 1000);
		const utc8Text = utc8.toISOString().replace("T", " ").slice(0, 19);
		const payloadEl = panel.querySelector('[data-role="payload"]');
		if (payloadEl) {
			const priceText = price === null ? "--" : price.toFixed(2);
			payloadEl.textContent = `${symbol}  ${priceText}  |  ${timestamp}  |  UTC+8 ${utc8Text}`;
		}
		if (price !== null && symbol !== "--") {
			sendTick(symbol, price, timestamp);
		}
		const statsEl = panel.querySelector('[data-role="stats"]');
		if (statsEl) {
			statsEl.textContent = `sent: ${sentCount}`;
		}
		const uptimeEl = panel.querySelector('[data-role="uptime"]');
		if (uptimeEl) {
			const uptimeSec = Math.max(0, Math.floor((timestamp - startAt) / 1000));
			const hours = Math.floor(uptimeSec / 3600);
			const minutes = Math.floor((uptimeSec % 3600) / 60);
			const seconds = uptimeSec % 60;
			uptimeEl.textContent = `uptime: ${hours}h${minutes}m${seconds}s`;
		}
		if (lastError) {
			updateStatus(panel, `send: ${lastError} | ${lastStatus}`, true);
		} else {
			const statusText = lastStatusOkAt
				? `${lastStatus} | ${Math.round((Date.now() - lastStatusOkAt) / 1000)}s`
				: lastStatus;
			updateStatus(panel, statusText, !nodeOnline);
		}
		fetchStatus();

		const noChangeTooLong = (timestamp - lastPriceChangeAt) >= CONFIG.refreshIfNoChangeMs;
		const uptimeTooLong = (timestamp - startAt) >= CONFIG.refreshAfterUptimeMs;
		const canReload = (timestamp - lastReloadAt) >= CONFIG.refreshCooldownMs;
		if ((noChangeTooLong || uptimeTooLong) && canReload) {
			lastReloadAt = timestamp;
			setTimeout(() => {
				location.reload();
			}, 200);
		}
	}

	updatePanel();
	const interval = window.setInterval(updatePanel, CONFIG.sendIntervalMs);

	window.addEventListener("beforeunload", () => {
		window.clearInterval(interval);
	});
})();
