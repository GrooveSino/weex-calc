import { DOM } from '../dom.js';
import { formatTime, TZ_LABEL } from '../formatters.js';
import { animateNumber } from '../animations/numberTween.js';

export function renderPrices(data) {
  const latestPricesEl = DOM.latestPrices();
  if (!latestPricesEl) return;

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
          <div class="ticker-price1">
            <span class="price-value">--</span>
            <span class="price-arrow">▲</span>
          </div>
          <div class="ticker-meta">--</div>
        </div>
        <div class="ticker" data-role="eth">
          <div class="ticker-title">ETH</div>
          <div class="ticker-price2">
            <span class="price-value">--</span>
            <span class="price-arrow">▲</span>
          </div>
          <div class="ticker-meta">--</div>
        </div>
      `;
    }
    const btcPriceEl = latestPricesEl.querySelector('[data-role="btc"] .ticker-price1');
    const btcMetaEl = latestPricesEl.querySelector('[data-role="btc"] .ticker-meta');
    const ethPriceEl = latestPricesEl.querySelector('[data-role="eth"] .ticker-price2');
    const ethMetaEl = latestPricesEl.querySelector('[data-role="eth"] .ticker-meta');
    if (btcPriceEl && !btcPriceEl.querySelector('.price-value')) {
      btcPriceEl.innerHTML = '<span class="price-value">--</span><span class="price-arrow">▲</span>';
    }
    if (ethPriceEl && !ethPriceEl.querySelector('.price-value')) {
      ethPriceEl.innerHTML = '<span class="price-value">--</span><span class="price-arrow">▲</span>';
    }
    const btcValueEl = btcPriceEl?.querySelector('.price-value') || null;
    const btcArrowEl = btcPriceEl?.querySelector('.price-arrow') || null;
    const ethValueEl = ethPriceEl?.querySelector('.price-value') || null;
    const ethArrowEl = ethPriceEl?.querySelector('.price-arrow') || null;
    if (btcValueEl) {
      animateNumber(btcValueEl, btcPrice !== null && btcPrice !== undefined ? Number(btcPrice) : null, {
        format: (val) => Number(val).toFixed(2),
        durationMs: 600,
        arrowEl: btcArrowEl,
        arrowOffsets: { up: -1, down: 1 },
      });
    }
    if (btcMetaEl) {
      btcMetaEl.textContent = btcTs ? formatTime(btcTs) : `latest ${TZ_LABEL}`;
    }
    if (ethValueEl) {
      animateNumber(ethValueEl, ethPrice !== null && ethPrice !== undefined ? Number(ethPrice) : null, {
        format: (val) => Number(val).toFixed(2),
        durationMs: 600,
        arrowEl: ethArrowEl,
        arrowOffsets: { up: -1, down: 1 },
      });
    }
    if (ethMetaEl) {
      ethMetaEl.textContent = ethTs ? formatTime(ethTs) : `latest ${TZ_LABEL}`;
    }
  } else {
    if (!latestPricesEl.querySelector('.line')) {
      latestPricesEl.innerHTML = '<div class="line">waiting...</div>';
    }
  }
}
