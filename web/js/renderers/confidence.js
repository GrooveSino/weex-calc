import { DOM } from '../dom.js';
import { fmt, fmtExp } from '../formatters.js';

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function blendColor(from, to, t) {
  const r = Math.round(lerp(from[0], to[0], t));
  const g = Math.round(lerp(from[1], to[1], t));
  const b = Math.round(lerp(from[2], to[2], t));
  return `rgb(${r}, ${g}, ${b})`;
}

function confidenceColor(deltaRatio) {
  const yellow = [201, 163, 75];
  const darkGreen = [11, 74, 59];
  const red = [194, 65, 12];
  const deepRed = [128, 28, 12];
  if (deltaRatio < 0) {
    if (deltaRatio >= -0.05) {
      return `rgb(${yellow.join(',')})`;
    }
    if (deltaRatio >= -0.10) {
      const t = (Math.abs(deltaRatio) - 0.05) / 0.05;
      return blendColor(yellow, red, t);
    }
    return `rgb(${deepRed.join(',')})`;
  }
  if (deltaRatio <= 0.10) {
    const t = deltaRatio / 0.10;
    return blendColor(yellow, darkGreen, t);
  }
  return `rgb(${darkGreen.join(',')})`;
}

function getConfidenceThreshold(fallback) {
  const confidenceInputEl = DOM.confidenceInput();
  if (confidenceInputEl) {
    const raw = Number(confidenceInputEl.value);
    if (Number.isFinite(raw)) {
      return raw / 100;
    }
  }
  if (fallback !== null && fallback !== undefined) {
    return Number(fallback);
  }
  return 0.65;
}

export function renderConfidence(data) {
  const confidenceEl = DOM.confidence();
  const confidenceValueMainEl = DOM.confidenceValueMain();
  const confidenceValueThresholdEl = DOM.confidenceValueThreshold();
  const confidenceFillEl = DOM.confidenceFill();
  const confidenceThresholdEl = DOM.confidenceThreshold();
  const confidenceFormulaEl = DOM.confidenceFormula();
  const sigmaFinalEl = DOM.sigmaFinal();
  const betaFinalEl = DOM.betaFinal();

  if (data.confidence !== null && data.confidence !== undefined) {
    const threshold = getConfidenceThreshold(data.confidence_threshold);
    const ratio = Math.max(0, Math.min(1, data.confidence / threshold));
    const hue = ratio * 120;
    if (confidenceValueMainEl) {
      confidenceValueMainEl.textContent = fmt(data.confidence, 3);
    }
    if (confidenceValueThresholdEl) {
      confidenceValueThresholdEl.textContent = `/ ${threshold.toFixed(2)}`;
    }
    if (confidenceEl) {
      confidenceEl.style.color = `hsl(${hue}, 65%, 35%)`;
    }
    if (betaFinalEl) {
      if (data.confidence < threshold) {
        betaFinalEl.classList.add('beta-unreliable');
        betaFinalEl.classList.remove('beta-ok');
      } else {
        betaFinalEl.classList.remove('beta-unreliable');
        betaFinalEl.classList.add('beta-ok');
      }
    }
    if (confidenceValueMainEl) {
      if (data.confidence < threshold) {
        confidenceValueMainEl.classList.add('is-low');
        confidenceValueMainEl.classList.remove('is-ok');
      } else {
        confidenceValueMainEl.classList.remove('is-low');
        confidenceValueMainEl.classList.add('is-ok');
      }
    }
    if (confidenceFillEl) {
      const fillRatio = Math.max(0, Math.min(1, data.confidence));
      const deltaRatio = threshold > 0 ? (data.confidence - threshold) / threshold : 0;
      confidenceFillEl.style.width = `${(fillRatio * 100).toFixed(1)}%`;
      confidenceFillEl.style.background = confidenceColor(deltaRatio);
    }
    if (confidenceThresholdEl) {
      confidenceThresholdEl.style.left = `${(threshold * 100).toFixed(1)}%`;
    }
    if (confidenceFormulaEl) {
      if (window.katex) {
        window.katex.render(
          '\\rho_{final} = \\frac{\\sum w_i \\rho_i}{\\sum w_i}',
          confidenceFormulaEl,
          { throwOnError: false }
        );
      } else {
        confidenceFormulaEl.textContent = 'ρ_final = Σ(wᵢ·ρᵢ) / Σwᵢ';
      }
    }
  } else {
    if (confidenceValueMainEl) {
      confidenceValueMainEl.textContent = '--';
    }
    if (confidenceValueThresholdEl) {
      confidenceValueThresholdEl.textContent = '/ --';
    }
    if (confidenceEl) {
      confidenceEl.style.color = '';
    }
    if (betaFinalEl) {
      betaFinalEl.classList.remove('beta-unreliable');
      betaFinalEl.classList.remove('beta-ok');
    }
    if (confidenceFillEl) confidenceFillEl.style.width = '0%';
    if (confidenceValueMainEl) {
      confidenceValueMainEl.classList.remove('is-low');
      confidenceValueMainEl.classList.remove('is-ok');
    }
    if (confidenceFormulaEl) {
      if (window.katex) {
        window.katex.render(
          '\\rho_{final} = \\frac{\\sum w_i \\rho_i}{\\sum w_i}',
          confidenceFormulaEl,
          { throwOnError: false }
        );
      } else {
        confidenceFormulaEl.textContent = 'ρ_final = Σ(wᵢ·ρᵢ) / Σwᵢ';
      }
    }
  }

  if (sigmaFinalEl) {
    sigmaFinalEl.textContent = data.sigma_final === null || data.sigma_final === undefined
      ? '--'
      : fmtExp(data.sigma_final, 3);
  }
}
