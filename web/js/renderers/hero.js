import { DOM } from '../dom.js';
import { fmt, formatDateTime } from '../formatters.js';
import { animateNumber } from '../animations/numberTween.js';

export function renderHero(data) {
  const statusEl = DOM.status();
  if (statusEl) statusEl.textContent = 'Live';

  const tsEl = DOM.timestamp();
  if (tsEl) tsEl.textContent = formatDateTime(data.ts);

  const betaFinalValueEl = DOM.betaFinalValue();
  const betaFinalArrowEl = DOM.betaFinalArrow();
  if (betaFinalValueEl) {
    const nextValue = data.beta_final === null || data.beta_final === undefined
      ? null
      : Number(data.beta_final);
    animateNumber(betaFinalValueEl, nextValue, {
      format: (val) => fmt(val),
      durationMs: 200,
      arrowEl: betaFinalArrowEl,
      arrowOffsets: { up: -3, down: 3 },
    });
  }

  const betaFinalRawEl = DOM.betaFinalRaw();
  if (betaFinalRawEl) {
    betaFinalRawEl.textContent = data.beta_final_raw === null || data.beta_final_raw === undefined
      ? '--'
      : `原始 β: ${fmt(data.beta_final_raw)}`;
  }
}
