import { DOM } from '../dom.js';
import { fmt } from '../formatters.js';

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

function getChipClass(hours) {
  if (hours === 2.0) return 'conservative';
  if (hours === 1.0) return 'balanced';
  if (hours === 0.5) return 'aggressive';
  return '';
}

function createWeightSummary(parts, totalWeight) {
  const summary = document.createElement('div');
  summary.className = 'weight-summary';

  parts.forEach(part => {
    const ratio = totalWeight > 0 ? part.weight / totalWeight : 0;
    const percent = totalWeight > 0 ? `${Math.round(ratio * 100)}%` : '--';
    const chip = document.createElement('div');
    const className = getChipClass(part.hours);
    chip.className = className ? `weight-chip ${className}` : 'weight-chip';
    chip.innerHTML = `
      <span class="weight-percent">${percent}</span>
      <span class="weight-title">${part.hours}h</span>
    `;
    summary.appendChild(chip);
  });

  return summary;
}

function createWeightBar(parts, totalWeight) {
  const bar = document.createElement('div');
  bar.className = 'weight-bar-stack';

  parts.forEach(part => {
    const ratio = totalWeight > 0 ? part.weight / totalWeight : 0;
    const seg = document.createElement('div');
    const className = getChipClass(part.hours);
    seg.className = className ? `weight-seg ${className}` : 'weight-seg';
    seg.style.width = `${(ratio * 100).toFixed(2)}%`;
    bar.appendChild(seg);
  });

  return bar;
}

function createWeightMeta(parts) {
  const metaList = document.createElement('div');
  metaList.className = 'weight-meta-list';

  parts.forEach(part => {
    const meta = document.createElement('span');
    meta.className = 'weight-meta';
    const betaText = part.beta === null ? '\\text{--}' : fmt(part.beta, 4);
    meta.setAttribute('data-katex', `\\beta_{${part.hours}h}=${betaText}`);
    metaList.appendChild(meta);
  });

  return metaList;
}

export function renderWeight(data) {
  const weightInfoEl = DOM.weightInfo();
  if (!weightInfoEl) return;

  const rawWeightParts = (data.weight_info || '').split('|').map(part => part.trim()).filter(Boolean);
  if (!rawWeightParts.length) {
    weightInfoEl.innerHTML = '<div class="weight-empty">waiting...</div>';
    return;
  }

  weightInfoEl.innerHTML = '';
  const parts = rawWeightParts.map(parseWeightPart).filter(Boolean);
  const totalWeight = parts.reduce((sum, part) => sum + (part.weight ?? 0), 0);

  weightInfoEl.appendChild(createWeightSummary(parts, totalWeight));
  weightInfoEl.appendChild(createWeightBar(parts, totalWeight));

  const metaList = createWeightMeta(parts);
  if (metaList.children.length) {
    weightInfoEl.appendChild(metaList);
  }

  const weightModeEl = DOM.weightMode();
  if (weightModeEl) {
    const modeLabel = data.weight_mode_desc || data.weight_mode || '--';
    weightModeEl.textContent = `${modeLabel} / EMA α=${data.ema_alpha ?? '--'}`;
  }

  const weightModeInfoEl = DOM.weightModeInfo();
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
}
