export const TZ_LABEL = 'UTC+8';

export function fmt(num, digits = 6) {
  if (num === null || num === undefined) return '--';
  return Number(num).toFixed(digits);
}

export function fmtExp(num, digits = 6) {
  if (num === null || num === undefined) return '--';
  return Number(num).toExponential(digits);
}

export function formatTime(ts) {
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

export function formatDateTime(ts) {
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

export function parseNumber(value) {
  const num = Number(value);
  return Number.isFinite(num) ? num : null;
}

export function normalizeName(name) {
  if (!name) return '';
  return name.replace(/\s+/g, '');
}

export function getConfigClass(name) {
  const clean = normalizeName(name);
  if (clean === '保守') return 'conservative';
  if (clean === '平衡') return 'balanced';
  if (clean === '激进') return 'aggressive';
  return '';
}
