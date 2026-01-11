import { DOM } from '../dom.js';
import { fmt, fmtExp } from '../formatters.js';

function setMathList(el, lines) {
  if (!el) return;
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

export function renderOLS(data) {
  const olsEl = DOM.olsFormula();
  const configs = data.configs || [];
  const lines = [];

  configs.forEach(cfg => {
    if (cfg.beta === null) return;
    const windowTag = `${cfg.window_hours}h`;
    lines.push(`\\beta_{${windowTag}} = \\frac{\\operatorname{Cov}(r_{btc}, r_{eth})}{\\operatorname{Var}(r_{eth})} = ${fmt(cfg.beta)}`);
    if (cfg.alpha !== null) {
      lines.push(`r_{btc} = \\alpha_{${windowTag}}(${fmtExp(cfg.alpha)}) + \\beta_{${windowTag}}(${fmt(cfg.beta)}) \\cdot r_{eth} + \\varepsilon(\\sigma_{${windowTag}}=${fmtExp(cfg.eps_std)})`);
    }
  });

  setMathList(olsEl, lines.length ? lines : ['waiting...']);
}
