import { DOM } from '../dom.js';
import { fmt, fmtExp, getConfigClass } from '../formatters.js';

export function renderPanels(data) {
  const panelsEl = DOM.panels();
  if (!panelsEl) return;

  const nowTs = data.ts;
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
        <div>采集点 (${cfg.window_hours}h)<br><strong>${cfg.capture_points ?? '--'}</strong></div>
        <div>对齐点<br><strong>${cfg.data_points ?? '--'}</strong></div>
        <div>状态<br><strong>${cfg.error ? cfg.error : 'ok'}</strong></div>
      </div>
    `;
    panelsEl.appendChild(panel);
  });
}
