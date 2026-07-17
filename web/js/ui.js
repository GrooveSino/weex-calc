import { DOM } from './dom.js';
import { fmt, fmtExp, normalizeName, parseNumber } from './formatters.js';

const HEDGE_COPY_DEFAULT_TEXT = '点击复制';
const HEDGE_COPY_TARGETS = [DOM.ethOutput, DOM.btcTotalOutput, DOM.ethTotalOutput];

export function initTooltips() {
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

export function renderKatexLabels() {
  if (!window.katex) return;
  document.querySelectorAll('[data-katex]:not([data-katex-init])').forEach(el => {
    window.katex.render(el.getAttribute('data-katex') || '', el, { throwOnError: false });
    el.setAttribute('data-katex-init', '1');
  });
}

export function updateHedgeOutputs(betaFinal) {
  const ethOutputEl = DOM.ethOutput();
  const btcTotalOutputEl = DOM.btcTotalOutput();
  const ethTotalOutputEl = DOM.ethTotalOutput();

  if (!betaFinal || betaFinal <= 0) {
    if (ethOutputEl) ethOutputEl.textContent = '--';
    if (btcTotalOutputEl) btcTotalOutputEl.textContent = '--';
    if (ethTotalOutputEl) ethTotalOutputEl.textContent = '--';
    return;
  }

  const btcInputEl = DOM.btcInput();
  const totalInputEl = DOM.totalInput();

  const btcAmount = parseNumber(btcInputEl?.value);
  if (btcAmount !== null && ethOutputEl) {
    ethOutputEl.textContent = (btcAmount * betaFinal).toFixed(2);
  }

  const totalAmount = parseNumber(totalInputEl?.value);
  if (totalAmount !== null && btcTotalOutputEl && ethTotalOutputEl) {
    const btcPart = totalAmount / (1 + betaFinal);
    const ethPart = totalAmount - btcPart;
    btcTotalOutputEl.textContent = btcPart.toFixed(2);
    ethTotalOutputEl.textContent = ethPart.toFixed(2);
  }
}

function getCopyableOutputValue(el) {
  if (!el) return null;
  const raw = (el.textContent || '').trim();
  if (!raw || raw === '--') return null;
  const numeric = Number(raw.replace(/,/g, ''));
  return Number.isFinite(numeric) ? raw : null;
}

async function writeToClipboard(text) {
  if (!text) return false;
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch (_) {}
  }
  try {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.setAttribute('readonly', '');
    textarea.style.position = 'fixed';
    textarea.style.opacity = '0';
    document.body.appendChild(textarea);
    textarea.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(textarea);
    return ok;
  } catch (_) {
    return false;
  }
}

function showCopyStatus(el, text) {
  if (!el || !window.tippy || !el._copyTippy) return;
  el._copyTippy.setContent(text);
  el._copyTippy.show();
  if (el._copyTipTimer) clearTimeout(el._copyTipTimer);
  el._copyTipTimer = setTimeout(() => {
    if (!el._copyTippy) return;
    el._copyTippy.hide();
    el._copyTippy.setContent(HEDGE_COPY_DEFAULT_TEXT);
  }, 1200);
}

export function initHedgeCopyHandlers() {
  HEDGE_COPY_TARGETS.map(getter => getter()).forEach(el => {
    if (!el) return;
    if (el.dataset.copyInit === '1') return;
    el.dataset.copyInit = '1';
    el.classList.add('is-copyable');

    if (window.tippy) {
      window.tippy(el, {
        theme: 'beta',
        placement: 'top',
        trigger: 'manual',
        content: HEDGE_COPY_DEFAULT_TEXT,
        maxWidth: 180,
        appendTo: document.body,
        boundary: document.body,
        popperOptions: {
          modifiers: [{ name: 'preventOverflow', options: { padding: 8 } }],
        },
      });
      if (el._tippy) {
        el._copyTippy = el._tippy;
      }
    }

    el.addEventListener('click', async () => {
      const value = getCopyableOutputValue(el);
      if (!value) {
        showCopyStatus(el, '暂无可复制数据');
        return;
      }
      const copied = await writeToClipboard(value);
      showCopyStatus(el, copied ? '已复制' : '复制失败');
    });
    el.addEventListener('keydown', async event => {
      if (event.key !== 'Enter' && event.key !== ' ') return;
      event.preventDefault();
      const value = getCopyableOutputValue(el);
      if (!value) {
        showCopyStatus(el, '暂无可复制数据');
        return;
      }
      const copied = await writeToClipboard(value);
      showCopyStatus(el, copied ? '已复制' : '复制失败');
    });
  });
}

export function initHedgeHandlers(getBeta) {
  const btcInputEl = DOM.btcInput();
  const totalInputEl = DOM.totalInput();
  const btcResetEl = DOM.btcReset();
  const totalResetEl = DOM.totalReset();

  if (btcInputEl) {
    btcInputEl.addEventListener('input', () => updateHedgeOutputs(getBeta()));
  }
  if (totalInputEl) {
    totalInputEl.addEventListener('input', () => updateHedgeOutputs(getBeta()));
  }
  if (btcResetEl && btcInputEl) {
    btcResetEl.addEventListener('click', () => {
      btcInputEl.value = '10000';
      updateHedgeOutputs(getBeta());
    });
  }
  if (totalResetEl && totalInputEl) {
    totalResetEl.addEventListener('click', () => {
      totalInputEl.value = '11000';
      updateHedgeOutputs(getBeta());
    });
  }
}

export function initConfidenceSlider(onChange) {
  const confidenceInputEl = DOM.confidenceInput();
  const confidenceThresholdEl = DOM.confidenceThreshold();
  if (!confidenceInputEl) return;

  confidenceInputEl.value = '65';

  const updateThreshold = () => {
    if (confidenceThresholdEl) {
      confidenceThresholdEl.style.left = `${confidenceInputEl.value}%`;
    }
  };

  confidenceInputEl.addEventListener('input', () => {
    updateThreshold();
    if (onChange) {
      onChange();
    }
  });

  updateThreshold();
}

function findAggressiveConfig(data) {
  const configs = data?.configs || [];
  return configs.find(cfg => normalizeName(cfg.name) === '激进' || cfg.window_hours === 0.5) || null;
}

function parseWeightPart(part) {
  const match = part.match(/^(\d+(?:\.\d+)?)h:\s*([0-9.]+)\s*\*\s*(.+)$/);
  if (!match) return null;
  const hours = Number(match[1]);
  const weight = Number(match[2]);
  return Number.isFinite(weight) ? { hours, weight } : null;
}

function getAggressiveWeight(data) {
  const raw = (data?.weight_info || '').split('|').map(part => part.trim()).filter(Boolean);
  const parts = raw.map(parseWeightPart).filter(Boolean);
  if (!parts.length) return null;
  const totalWeight = parts.reduce((sum, part) => sum + (part.weight ?? 0), 0);
  const aggressive = parts.find(part => part.hours === 0.5);
  if (!aggressive || totalWeight <= 0) return null;
  return aggressive.weight / totalWeight;
}

export function renderGlossary(data) {
  const glossaryTableEl = DOM.glossaryTable();
  if (!glossaryTableEl) return;
  const aggressive = findAggressiveConfig(data);
  const betaValue = aggressive?.beta ?? null;
  const vValue = aggressive?.beta_volatility ?? null;
  const sigmaBeta = (vValue !== null && betaValue !== null)
    ? Math.abs(betaValue) * vValue
    : null;
  const weightRatio = getAggressiveWeight(data);
  const tauValue = data?.stability_thresholds?.[aggressive?.name ?? ''] ?? null;
  const values = {
    beta: betaValue !== null ? fmt(betaValue) : '--',
    rho: aggressive?.correlation !== null && aggressive?.correlation !== undefined
      ? fmt(aggressive.correlation)
      : '--',
    alpha: aggressive?.alpha !== null && aggressive?.alpha !== undefined
      ? fmtExp(aggressive.alpha, 2)
      : '--',
    eps: aggressive?.eps_latest !== null && aggressive?.eps_latest !== undefined
      ? fmtExp(aggressive.eps_latest, 2)
      : aggressive?.eps_mean !== null && aggressive?.eps_mean !== undefined
        ? fmtExp(aggressive.eps_mean, 2)
        : '--',
    v: vValue !== null ? Number(vValue).toFixed(5) : '--',
    tau: tauValue !== null ? Number(tauValue).toFixed(5) : '--',
    sigmaBeta: sigmaBeta !== null ? fmtExp(sigmaBeta, 2) : '--',
    weight: weightRatio !== null ? `${Math.round(weightRatio * 100)}%` : '--',
    betaFinal: data?.beta_final !== null && data?.beta_final !== undefined
      ? fmt(data.beta_final)
      : '--',
    sigmaFinal: data?.sigma_final !== null && data?.sigma_final !== undefined
      ? fmtExp(data.sigma_final, 2)
      : '--',
    cov: aggressive?.cov !== null && aggressive?.cov !== undefined ? fmtExp(aggressive.cov, 2) : '--',
    varEth: aggressive?.var_eth !== null && aggressive?.var_eth !== undefined ? fmtExp(aggressive.var_eth, 2) : '--',
    stdBtc: aggressive?.std_btc !== null && aggressive?.std_btc !== undefined ? fmtExp(aggressive.std_btc, 2) : '--',
    stdEth: aggressive?.std_eth !== null && aggressive?.std_eth !== undefined ? fmtExp(aggressive.std_eth, 2) : '--',
  };
  const aggressiveNote = '（仅展示激进窗口）';
  const rows = [
    {
      symbol: '\\beta_{final}',
      english: 'final beta',
      chinese: '融合 Beta',
      meaning: '多时间窗口 Beta 的综合结果，代表稳定与实时性的平衡。',
      usage: '通过动态/固定权重融合，用于最终对冲比例。',
      value: values.betaFinal,
      source: '\\beta_{final} = \\frac{\\sum w_i\\,\\beta_i}{\\sum w_i}',
    },
    {
      symbol: '\\sigma_{final}',
      english: 'final residual std',
      chinese: '融合残差强度',
      meaning: '融合后的残差噪声强度，值越大代表整体噪声越高。',
      usage: '用于判断最终 beta 的噪声水平与可信度。',
      value: values.sigmaFinal,
      source: '\\sigma_{final} = \\frac{\\sum w_i\\,\\sigma_{\\varepsilon,i}}{\\sum w_i}',
    },
    {
      symbol: '\\beta',
      english: 'beta',
      chinese: '对冲系数',
      meaning: '衡量 ETH 变化 1% 时，BTC 通常变化多少，体现联动方向与幅度。',
      usage: `作为 OLS 斜率、窗口 Beta 与最终融合 beta_final；指导对冲比例计算。${aggressiveNote}`,
      value: values.beta,
      scope: 'aggressive',
      source: '\\beta = \\frac{\\operatorname{Cov}(r_{btc}, r_{eth})}{\\operatorname{Var}(r_{eth})}',
    },
    {
      symbol: '\\rho',
      english: 'correlation',
      chinese: '相关性',
      meaning: '衡量两资产收益率线性联动程度，越接近 1 同向越稳定，越接近 -1 反向越稳定。',
      usage: `作为可信度与动态权重的重要输入；低相关会削弱该窗口权重。${aggressiveNote}`,
      value: values.rho,
      scope: 'aggressive',
      source: '\\rho = \\frac{\\operatorname{Cov}(r_{btc}, r_{eth})}{\\sigma_{btc}\\,\\sigma_{eth}}',
    },
    {
      symbol: '\\alpha',
      english: 'alpha',
      chinese: '截距',
      meaning: '回归线的基准偏移，表示在零收益率时的偏差水平。',
      usage: `用于 OLS 拟合展示与残差计算；不参与下单与权重决策。${aggressiveNote}`,
      value: values.alpha,
      scope: 'aggressive',
      source: '\\alpha = \\bar{r}_{btc} - \\beta\\,\\bar{r}_{eth}',
    },
    {
      symbol: '\\varepsilon',
      english: 'epsilon',
      chinese: '残差',
      meaning: '模型未解释的偏差，代表噪声或短期异常波动。',
      usage: `展示当前残差水平（优先最新值，其次均值）；残差标准差用于噪声评估。${aggressiveNote}`,
      value: values.eps,
      scope: 'aggressive',
      source: 'r_{btc} = \\alpha + \\beta r_{eth} + \\varepsilon',
    },
    {
      symbol: '\\sigma_{\\varepsilon}',
      english: 'residual std',
      chinese: '残差标准差',
      meaning: '残差的波动尺度，值越大表示噪声越大、模型解释力越弱。',
      usage: `用于稳定性与动态权重惩罚，抑制高噪声窗口的影响。${aggressiveNote}`,
      value: values.eps,
      scope: 'aggressive',
      source: '\\sigma_{\\varepsilon} = \\sqrt{\\frac{1}{n}\\sum (\\varepsilon_i - \\bar{\\varepsilon})^2}',
    },
    {
      symbol: 'v',
      english: 'beta volatility',
      chinese: '相对波动率',
      meaning: 'Beta 的相对波动程度，值越大说明 beta 越不稳定。',
      usage: `用于稳定性判断与权重惩罚（不稳定会被削权）。${aggressiveNote}`,
      value: values.v,
      scope: 'aggressive',
      source: 'v = \\frac{\\sigma_{\\beta}}{|\\beta|}',
    },
    {
      symbol: '\\tau',
      english: 'stability threshold',
      chinese: '稳定性阈值',
      meaning: '判定 beta 是否稳定的阈值界限。',
      usage: `当 v 超过 \\tau 时，认为该窗口不稳定并削弱权重。${aggressiveNote}`,
      value: values.tau,
      scope: 'aggressive',
      valueClass: 'glossary-const',
      source: 'v \\le \\tau \\Rightarrow \\text{stable}',
    },
    {
      symbol: '\\sigma_{\\beta}',
      english: 'beta std',
      chinese: 'beta 标准差',
      meaning: 'Beta 在历史窗口中的波动尺度。',
      usage: `用于计算 v（相对波动率）。${aggressiveNote}`,
      value: values.sigmaBeta,
      scope: 'aggressive',
      source: '\\sigma_{\\beta} = \\sqrt{\\frac{1}{n}\\sum (\\beta_i - \\bar{\\beta})^2}',
    },
    {
      symbol: 'w_i',
      english: 'weight',
      chinese: '权重',
      meaning: '每个时间窗口对最终 beta 的贡献比例。',
      usage: `动态/固定权重融合，决定 beta_final 的构成。${aggressiveNote}`,
      value: values.weight,
      scope: 'aggressive',
      source: '\\beta_{final} = \\frac{\\sum w_i\\,\\beta_i}{\\sum w_i}',
    },
    {
      symbol: 'r_{btc}, r_{eth}',
      english: 'return',
      chinese: '收益率',
      meaning: '价格相对变化率，统一量纲后便于比较不同资产的联动。',
      usage: '作为回归输入，计算协方差、方差与相关性。',
      value: '--',
      source: 'r_t = \\frac{P_t - P_{t-1}}{P_{t-1}}',
    },
    {
      symbol: '\\operatorname{Cov}',
      english: 'covariance',
      chinese: '协方差',
      meaning: '衡量两个序列是否同向/反向波动，以及这种联动的强弱。',
      usage: `决定联动方向与强弱；是 OLS 斜率与相关性的核心分子。${aggressiveNote}`,
      value: values.cov,
      scope: 'aggressive',
      source: '\\operatorname{Cov}(x,y) = \\frac{1}{n}\\sum (x_i-\\bar{x})(y_i-\\bar{y})',
    },
    {
      symbol: '\\operatorname{Var}',
      english: 'variance',
      chinese: '方差',
      meaning: '单序列波动强度，值越大表示波动越剧烈。',
      usage: `作为 OLS 斜率分母，决定 beta 的缩放。${aggressiveNote}`,
      value: values.varEth,
      scope: 'aggressive',
      source: '\\operatorname{Var}(x) = \\frac{1}{n}\\sum (x_i-\\bar{x})^2',
    },
    {
      symbol: '\\sigma',
      english: 'std dev',
      chinese: '标准差',
      meaning: '方差的平方根，直观表示波动幅度。',
      usage: `作为相关性分母，并用于展示 BTC/ETH 波动。${aggressiveNote}`,
      valueHtml: `<div class="glossary-lines"><span>BTC</span><span>${values.stdBtc}</span><span>ETH</span><span>${values.stdEth}</span></div>`,
      scope: 'aggressive',
      source: '\\sigma = \\sqrt{\\operatorname{Var}}',
    },
  ];
  const tbody = glossaryTableEl.querySelector('tbody');
  tbody.innerHTML = '';
  rows.forEach(row => {
    const tr = document.createElement('tr');
    const symbolCell = document.createElement('td');
    symbolCell.className = 'glossary-math';
    if (row.scope) {
      const symbolWrap = document.createElement('span');
      symbolWrap.className = 'glossary-scope';
      if (window.katex) {
        window.katex.render(row.symbol, symbolWrap, { throwOnError: false });
      } else {
        symbolWrap.textContent = row.symbol;
      }
      symbolCell.appendChild(symbolWrap);
    } else if (window.katex) {
      window.katex.render(row.symbol, symbolCell, { throwOnError: false });
    } else {
      symbolCell.textContent = row.symbol;
    }
    const englishCell = document.createElement('td');
    englishCell.textContent = row.english;
    const chineseCell = document.createElement('td');
    chineseCell.textContent = row.chinese;
    const meaningCell = document.createElement('td');
    meaningCell.textContent = row.meaning;
    const usageCell = document.createElement('td');
    usageCell.textContent = row.usage;
    const valueCell = document.createElement('td');
    valueCell.className = 'glossary-value';
    if (row.valueClass) {
      valueCell.classList.add(row.valueClass);
    }
    if (row.valueHtml) {
      valueCell.innerHTML = row.valueHtml;
      valueCell.classList.add('glossary-value--stacked');
    } else {
      valueCell.textContent = row.value ?? '--';
    }
    const sourceCell = document.createElement('td');
    sourceCell.className = 'glossary-math';
    if (window.katex) {
      window.katex.render(row.source, sourceCell, { throwOnError: false });
    } else {
      sourceCell.textContent = row.source;
    }
    tr.appendChild(symbolCell);
    tr.appendChild(englishCell);
    tr.appendChild(chineseCell);
    tr.appendChild(meaningCell);
    tr.appendChild(usageCell);
    tr.appendChild(valueCell);
    tr.appendChild(sourceCell);
    tbody.appendChild(tr);
  });
}
