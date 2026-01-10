const statusEl = document.getElementById('status');
const tsEl = document.getElementById('timestamp');
const betaFinalEl = document.getElementById('betaFinal');
const betaFinalRawEl = document.getElementById('betaFinalRaw');
const orderNoteEl = document.getElementById('orderNote');
const exampleEl = document.getElementById('example');
const weightInfoEl = document.getElementById('weightInfo');
const olsEl = document.getElementById('olsFormula');
const panelsEl = document.getElementById('panels');
const breakdownEl = document.getElementById('betaBreakdown');
const confidenceEl = document.getElementById('confidence');
const confidenceFormulaEl = document.getElementById('confidenceFormula');
const sigmaFinalEl = document.getElementById('sigmaFinal');
const latestPricesEl = document.getElementById('latestPrices');
const weightModeEl = document.getElementById('weightMode');
const weightModeInfoEl = document.getElementById('weightModeInfo');
const TZ_LABEL = 'UTC+8';

function fmt(num, digits = 6) {
  if (num === null || num === undefined) return '--';
  return Number(num).toFixed(digits);
}

function fmtExp(num, digits = 6) {
  if (num === null || num === undefined) return '--';
  return Number(num).toExponential(digits);
}

function setList(el, lines) {
  el.innerHTML = '';
  lines.forEach(line => {
    const div = document.createElement('div');
    div.className = 'line';
    div.textContent = line;
    el.appendChild(div);
  });
}

function setChips(el, lines) {
  el.innerHTML = '';
  lines.forEach(line => {
    const div = document.createElement('div');
    div.className = 'chip';
    if (window.katex) {
      window.katex.render(line, div, { throwOnError: false });
    } else {
      div.textContent = line;
    }
    el.appendChild(div);
  });
}

function setMathList(el, lines) {
  el.innerHTML = '';
  lines.forEach(entry => {
    const line = typeof entry === 'string' ? entry : entry.text;
    const className = typeof entry === 'string' ? '' : entry.className;
    const div = document.createElement('div');
    div.className = className ? `line ${className}` : 'line';
    if (window.katex) {
      window.katex.render(line, div, { throwOnError: false });
    } else {
      div.textContent = line;
    }
    el.appendChild(div);
  });
}

function normalizeName(name) {
  if (!name) return '';
  return name.replace(/\s+/g, '');
}

function getConfigClass(name) {
  const clean = normalizeName(name);
  if (clean === '保守') return 'conservative';
  if (clean === '平衡') return 'balanced';
  if (clean === '激进') return 'aggressive';
  return '';
}

function parseWeightPart(part) {
  const match = part.match(/^(\d+(?:\.\d+)?)h:\s*([0-9.]+)\s*\*\s*(.+)$/);
  if (!match) return null;
  const hours = Number(match[1]);
  const weight = Number(match[2]);
  const betaText = match[3].trim();
  const betaValue = Number(betaText);
  return {
    hours,
    weight: Number.isFinite(weight) ? weight : null,
    beta: Number.isFinite(betaValue) ? betaValue : null,
    betaText,
  };
}

function initTooltips() {
  if (!window.tippy) return;
  document.querySelectorAll('[data-tippy-content]').forEach(el => {
    const content = el.getAttribute('data-tippy-content') || '';
    if (el._tippy) {
      el._tippy.setContent(content);
      return;
    }
    window.tippy(el, {
      theme: 'beta',
      placement: 'top',
      content,
      maxWidth: 320,
      appendTo: document.body,
      boundary: document.body,
      popperOptions: {
        modifiers: [{ name: 'preventOverflow', options: { padding: 8 } }],
      },
    });
  });
}

function renderKatexLabels() {
  if (!window.katex) return;
  document.querySelectorAll('[data-katex]:not([data-katex-init])').forEach(el => {
    window.katex.render(el.getAttribute('data-katex') || '', el, { throwOnError: false });
    el.setAttribute('data-katex-init', '1');
  });
}

function formatTime(ts) {
  if (!ts) return `-- ${TZ_LABEL}`;
  try {
    return new Intl.DateTimeFormat('zh-CN', {
      timeZone: 'Asia/Shanghai',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    }).format(new Date(ts * 1000)) + ` ${TZ_LABEL}`;
  } catch (err) {
    return new Date(ts * 1000).toLocaleTimeString() + ` ${TZ_LABEL}`;
  }
}

function formatDateTime(ts) {
  if (!ts) return `-- ${TZ_LABEL}`;
  try {
    return new Intl.DateTimeFormat('zh-CN', {
      timeZone: 'Asia/Shanghai',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    }).format(new Date(ts * 1000)) + ` ${TZ_LABEL}`;
  } catch (err) {
    return new Date(ts * 1000).toLocaleString() + ` ${TZ_LABEL}`;
  }
}

function update(data) {
  statusEl.textContent = 'Live';
  const nowTs = data.ts;
  tsEl.textContent = formatDateTime(nowTs);
  betaFinalEl.textContent = data.beta_final === null ? '--' : fmt(data.beta_final);
  if (betaFinalRawEl) {
    betaFinalRawEl.textContent = data.beta_final_raw === null || data.beta_final_raw === undefined
      ? '--'
      : `原始 β: ${fmt(data.beta_final_raw)}`;
  }
  if (data.example) {
    exampleEl.textContent = `BTC 多 ${data.example.btc_long.toFixed(0)} → ETH 空 ${data.example.eth_short.toFixed(0)}`;
  }
  if (orderNoteEl) {
    orderNoteEl.textContent = '顺序：先 BTC 建仓，再用 ETH 反向对冲';
  }
  const rawWeightParts = (data.weight_info || '').split('|').map(part => part.trim()).filter(Boolean);
  if (rawWeightParts.length) {
    weightInfoEl.innerHTML = '';
    const parsedParts = rawWeightParts.map(parseWeightPart).filter(Boolean);
    const totalWeight = parsedParts.reduce((sum, part) => sum + (part.weight ?? 0), 0);
    const summary = document.createElement('div');
    summary.className = 'weight-summary';
    const bar = document.createElement('div');
    bar.className = 'weight-bar-stack';
    const metaList = document.createElement('div');
    metaList.className = 'weight-meta-list';
    let cumulative = 0;
    parsedParts.forEach(part => {
      const ratio = totalWeight > 0 ? part.weight / totalWeight : 0;
      const percent = totalWeight > 0 ? `${Math.round(ratio * 100)}%` : '--';
      const chip = document.createElement('div');
      chip.className = 'weight-chip';
      if (part.hours === 2.0) chip.classList.add('conservative');
      if (part.hours === 1.0) chip.classList.add('balanced');
      if (part.hours === 0.5) chip.classList.add('aggressive');
      chip.innerHTML = `
        <span class="weight-percent">${percent}</span>
        <span class="weight-title">${part.hours}h</span>
      `;
      summary.appendChild(chip);
      const seg = document.createElement('div');
      seg.className = 'weight-seg';
      if (part.hours === 2.0) seg.classList.add('conservative');
      if (part.hours === 1.0) seg.classList.add('balanced');
      if (part.hours === 0.5) seg.classList.add('aggressive');
      seg.style.width = `${(ratio * 100).toFixed(2)}%`;
      bar.appendChild(seg);
      cumulative += ratio;
      const meta = document.createElement('span');
      meta.className = 'weight-meta';
      const betaText = part.beta === null ? '\\text{--}' : fmt(part.beta, 4);
      meta.setAttribute('data-katex', `\\beta_{${part.hours}h}=${betaText}`);
      metaList.appendChild(meta);
    });
    weightInfoEl.appendChild(summary);
    weightInfoEl.appendChild(bar);
    if (metaList.children.length) {
      weightInfoEl.appendChild(metaList);
    }
  } else {
    weightInfoEl.innerHTML = '<div class="weight-empty">waiting...</div>';
  }

  if (data.confidence !== null && data.confidence !== undefined) {
    const threshold = data.confidence_threshold ?? 0.6;
    const ratio = Math.max(0, Math.min(1, data.confidence / threshold));
    const hue = ratio * 120;
    confidenceEl.textContent = `${fmt(data.confidence, 3)} / ${threshold.toFixed(2)}`;
    confidenceEl.style.color = `hsl(${hue}, 65%, 35%)`;
    if (window.katex) {
      window.katex.render('\\rho_{final} = \\frac{\\sum w_i \\rho_i}{\\sum w_i}', confidenceFormulaEl, { throwOnError: false });
    } else {
      confidenceFormulaEl.textContent = 'ρ_final = Σ(wᵢ·ρᵢ) / Σwᵢ';
    }
  } else {
    confidenceEl.textContent = '--';
    confidenceEl.style.color = '';
    if (window.katex) {
      window.katex.render('\\rho_{final} = \\frac{\\sum w_i \\rho_i}{\\sum w_i}', confidenceFormulaEl, { throwOnError: false });
    } else {
      confidenceFormulaEl.textContent = 'ρ_final = Σ(wᵢ·ρᵢ) / Σwᵢ';
    }
  }
  if (sigmaFinalEl) {
    sigmaFinalEl.textContent = data.sigma_final === null || data.sigma_final === undefined
      ? '--'
      : fmtExp(data.sigma_final, 3);
  }

  if (weightModeEl) {
    const modeLabel = data.weight_mode_desc || data.weight_mode || '--';
    weightModeEl.textContent = `${modeLabel} / EMA α=${data.ema_alpha ?? '--'}`;
  }
  if (weightModeInfoEl) {
    const mode = data.weight_mode || 'dynamic';
    if (mode === 'dynamic') {
      weightModeInfoEl.setAttribute(
        'data-tippy-content',
        '动态权重：按相关性(ρ)和残差σ_ε自适应分配权重；EMA用于平滑beta_final。'
      );
    } else {
      weightModeInfoEl.setAttribute(
        'data-tippy-content',
        '固定权重：使用预设权重融合各窗口beta；EMA用于平滑beta_final。'
      );
    }
  }

  const lines = [];
  const betaLines = [];
  (data.configs || []).forEach(cfg => {
    const stability = cfg.beta_stable === null || cfg.beta_stable === undefined
      ? '等待数据'
      : (cfg.beta_stable ? '稳定' : '波动');
    const volatilityValue = cfg.beta_volatility !== null && cfg.beta_volatility !== undefined
      ? Number(cfg.beta_volatility).toFixed(5)
      : null;
    const stabilitySigma = volatilityValue ? `\\,(v=${volatilityValue})` : '';
    const cfgClass = getConfigClass(cfg.name);
    const threshold = data.stability_thresholds?.[cfg.name];
    const thresholdText = threshold !== undefined ? `\\,(\\tau=${Number(threshold).toFixed(5)})` : '';
    const lineClass = cfg.beta_stable === null || cfg.beta_stable === undefined
      ? cfgClass
      : `${cfgClass} ${cfg.beta_stable ? 'stable' : 'unstable'}`.trim();
    const betaLine = `\\text{${cfg.name}}:\\; \\beta = ${fmt(cfg.beta)}\\quad \\rho = ${fmt(cfg.correlation)}\\quad \\text{稳定性} = \\text{${stability}}${stabilitySigma}\\quad \\text{阈值} = ${thresholdText}`;
    betaLines.push({ text: betaLine, className: lineClass });
    if (cfg.beta === null) return;
    const windowTag = `${cfg.window_hours}h`;
    lines.push(`\\beta_{${windowTag}} = \\frac{\\operatorname{Cov}(r_{btc}, r_{eth})}{\\operatorname{Var}(r_{eth})} = ${fmt(cfg.beta)}`);
    if (cfg.alpha !== null) {
      lines.push(`r_{btc} = \\alpha_{${windowTag}}(${fmtExp(cfg.alpha)}) + \\beta_{${windowTag}}(${fmt(cfg.beta)}) \\cdot r_{eth} + \\varepsilon(\\sigma_{${windowTag}}=${fmtExp(cfg.eps_std)})`);
    }
  });
  setMathList(olsEl, lines.length ? lines : ['waiting...']);
  setMathList(breakdownEl, betaLines.length ? betaLines : ['waiting...']);

  if (data.latest_prices) {
    const btcPrice = data.latest_prices.btc?.price;
    const btcTs = data.latest_prices.btc?.ts;
    const ethPrice = data.latest_prices.eth?.price;
    const ethTs = data.latest_prices.eth?.ts;
    const btcEl = latestPricesEl.querySelector('[data-role="btc"]');
    const ethEl = latestPricesEl.querySelector('[data-role="eth"]');
    if (!btcEl || !ethEl) {
      latestPricesEl.innerHTML = `
        <div class="ticker" data-role="btc">
          <div class="ticker-title">BTC</div>
          <div class="ticker-price1">--</div>
          <div class="ticker-meta">--</div>
        </div>
        <div class="ticker" data-role="eth">
          <div class="ticker-title">ETH</div>
          <div class="ticker-price2">--</div>
          <div class="ticker-meta">--</div>
        </div>
      `;
    }
    const btcPriceEl = latestPricesEl.querySelector('[data-role="btc"] .ticker-price1');
    const btcMetaEl = latestPricesEl.querySelector('[data-role="btc"] .ticker-meta');
    const ethPriceEl = latestPricesEl.querySelector('[data-role="eth"] .ticker-price2');
    const ethMetaEl = latestPricesEl.querySelector('[data-role="eth"] .ticker-meta');
    if (btcPriceEl) {
      btcPriceEl.textContent = btcPrice ? Number(btcPrice).toFixed(2) : '--';
    }
    if (btcMetaEl) {
      btcMetaEl.textContent = btcTs ? formatTime(btcTs) : `latest ${TZ_LABEL}`;
    }
    if (ethPriceEl) {
      ethPriceEl.textContent = ethPrice ? Number(ethPrice).toFixed(2) : '--';
    }
    if (ethMetaEl) {
      ethMetaEl.textContent = ethTs ? formatTime(ethTs) : `latest ${TZ_LABEL}`;
    }
  } else {
    if (!latestPricesEl.querySelector('.line')) {
      latestPricesEl.innerHTML = '<div class="line">waiting...</div>';
    }
  }

  panelsEl.innerHTML = '';
  (data.configs || []).forEach(cfg => {
    const panel = document.createElement('div');
    const panelClass = getConfigClass(cfg.name);
    panel.className = panelClass ? `card panel ${panelClass}` : 'card panel';
    const panelVolatility = cfg.beta_volatility !== null && cfg.beta_volatility !== undefined
      ? Number(cfg.beta_volatility).toFixed(5)
      : null;
    let countdownText = '--';
    if (cfg.refresh_interval <= 1) {
      countdownText = '实时更新';
    } else if (cfg.updated_at) {
      const elapsed = Math.max(0, nowTs - cfg.updated_at);
      const remaining = Math.max(0, cfg.refresh_interval - elapsed);
      countdownText = `${Math.ceil(remaining)}s`;
    }
    const statusClass = cfg.beta_stable === null || cfg.beta_stable === undefined
      ? 'status-pending'
      : (cfg.beta_stable ? 'status-stable' : 'status-unstable');
    panel.innerHTML = `
      <h3>${cfg.name}</h3>
      <small>${cfg.window_hours}h / ${cfg.refresh_interval}s</small>
      <div class="kv">
        <div>Beta<br><strong>${fmt(cfg.beta)}</strong></div>
        <div>Corr<br><strong>${fmt(cfg.correlation)}</strong></div>
        <div>倒计时<br><strong>${countdownText}</strong></div>
        <div>稳定性<br><strong class="${statusClass}">${cfg.beta_stable ? '稳定' : (cfg.beta_stable === false ? '波动' : '等待')}</strong></div>
        <div>Volatility<br><strong>${panelVolatility ?? '--'}</strong></div>
        <div>Cov<br><strong>${fmtExp(cfg.cov)}</strong></div>
        <div>Var_eth<br><strong>${fmtExp(cfg.var_eth)}</strong></div>
        <div>Std_btc<br><strong>${fmtExp(cfg.std_btc)}</strong></div>
        <div>Std_eth<br><strong>${fmtExp(cfg.std_eth)}</strong></div>
        <div>点数<br><strong>${cfg.data_points ?? '--'}</strong></div>
        <div>状态<br><strong>${cfg.error ? cfg.error : 'ok'}</strong></div>
      </div>
    `;
    panelsEl.appendChild(panel);
  });
  initTooltips();
  renderKatexLabels();
}

async function refresh() {
  try {
    const res = await fetch('/api/state');
    const data = await res.json();
    if (data.error) {
      statusEl.textContent = data.error;
      return;
    }
    update(data);
  } catch (err) {
    statusEl.textContent = '无法连接 /api/state，请使用服务端 URL 访问该页面';
  }
}

setInterval(refresh, 1000);
refresh();
initTooltips();
renderKatexLabels();
