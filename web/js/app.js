import { fetchState } from './api.js';
import { DOM } from './dom.js';
import { renderHero } from './renderers/hero.js';
import { renderWeight } from './renderers/weight.js';
import { renderConfidence } from './renderers/confidence.js';
import { renderConfig } from './renderers/config.js';
import { renderOLS } from './renderers/ols.js';
import { renderPrices } from './renderers/prices.js';
import { renderPanels } from './renderers/panels.js';
import {
  initTooltips,
  initHedgeHandlers,
  initHedgeCopyHandlers,
  initConfidenceSlider,
  renderGlossary,
  renderKatexLabels,
  updateHedgeOutputs,
} from './ui.js';

let currentBetaFinal = null;
let lastPayload = null;

function applyData(data) {
  lastPayload = data;
  currentBetaFinal = data.beta_final === null || data.beta_final === undefined
    ? null
    : Number(data.beta_final);

  renderHero(data);
  updateHedgeOutputs(currentBetaFinal);
  renderWeight(data);
  renderConfidence(data);
  renderConfig(data);
  renderOLS(data);
  renderPrices(data);
  renderPanels(data);
  renderGlossary(data);
  initTooltips();
  renderKatexLabels();
}

async function refresh() {
  try {
    const data = await fetchState();
    applyData(data);
  } catch (err) {
    const statusEl = DOM.status();
    if (statusEl) {
      statusEl.textContent = err?.message
        ? err.message
        : '无法连接 /api/state，请使用服务端 URL 访问该页面';
    }
  }
}

export function start() {
  initTooltips();
  renderKatexLabels();
  initHedgeHandlers(() => currentBetaFinal);
  initHedgeCopyHandlers();
  initConfidenceSlider(() => {
    if (lastPayload) {
      renderConfidence(lastPayload);
      renderKatexLabels();
      initTooltips();
    }
  });
  renderGlossary();

  refresh();
  setInterval(refresh, 1000);
}
