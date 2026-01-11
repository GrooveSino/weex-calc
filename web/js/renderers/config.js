import { DOM } from '../dom.js';
import { fmt, fmtExp, getConfigClass } from '../formatters.js';

export function renderConfig(data) {
  const breakdownEl = DOM.betaBreakdown();
  const configs = data.configs || [];

  if (breakdownEl) {
    breakdownEl.innerHTML = '';
  }

  configs.forEach(cfg => {
    const stability = cfg.beta_stable === null || cfg.beta_stable === undefined
      ? '等待'
      : (cfg.beta_stable ? '稳定' : '波动');
    const volatilityValue = cfg.beta_volatility !== null && cfg.beta_volatility !== undefined
      ? Number(cfg.beta_volatility).toFixed(5)
      : '--';
    const epsStdValue = cfg.eps_std !== null && cfg.eps_std !== undefined
      ? Number(cfg.eps_std).toExponential(2)
      : '--';
    const threshold = data.stability_thresholds?.[cfg.name];
    const thresholdText = threshold !== undefined ? Number(threshold).toFixed(5) : '--';
    const cfgClass = getConfigClass(cfg.name);
    const lineClass = cfg.beta_stable === null || cfg.beta_stable === undefined
      ? cfgClass
      : `${cfgClass} ${cfg.beta_stable ? 'stable' : 'unstable'}`.trim();

    if (breakdownEl) {
      const row = document.createElement('div');
      row.className = lineClass ? `config-row ${lineClass}` : 'config-row';
      row.innerHTML = `
        <div class="config-left">
          <div class="config-name">${cfg.name}</div>
          <div class="config-status ${cfg.beta_stable ? 'is-stable' : (cfg.beta_stable === false ? 'is-unstable' : 'is-waiting')}">${stability}</div>
        </div>
        <div class="config-right">
          <div class="config-metric">
            <span class="metric-symbol" data-katex="\\beta"></span>
            <span class="metric-label">Beta</span>
            <span class="metric-value">${fmt(cfg.beta)}</span>
          </div>
          <div class="config-metric">
            <span class="metric-symbol" data-katex="\\rho"></span>
            <span class="metric-label">相关性</span>
            <span class="metric-value">${fmt(cfg.correlation)}</span>
          </div>
          <div class="config-metric">
            <span class="metric-symbol" data-katex="v"></span>
            <span class="metric-label">波动</span>
            <span class="metric-value">${volatilityValue}</span>
          </div>
          <div class="config-metric">
            <span class="metric-symbol" data-katex="\\sigma_{\\varepsilon}"></span>
            <span class="metric-label">残差</span>
            <span class="metric-value">${epsStdValue}</span>
          </div>
          <div class="config-metric">
            <span class="metric-symbol" data-katex="\\tau"></span>
            <span class="metric-label">阈值</span>
            <span class="metric-value">${thresholdText}</span>
          </div>
        </div>
      `;
      breakdownEl.appendChild(row);
    }
  });

  if (breakdownEl && !configs.length) {
    breakdownEl.innerHTML = '<div class="config-row is-empty">waiting...</div>';
  }
}
