const states = new WeakMap();

function getState(valueEl) {
  if (states.has(valueEl)) {
    return states.get(valueEl);
  }
  const state = {
    lastValue: null,
    animId: null,
    arrowTimeoutId: null,
    lastArrowDirection: null,
  };
  states.set(valueEl, state);
  return state;
}

function toggleArrowFade(state, arrowEl) {
  if (!arrowEl) return;
  arrowEl.classList.add('is-toggle');
  if (state.arrowTimeoutId) {
    clearTimeout(state.arrowTimeoutId);
  }
  state.arrowTimeoutId = setTimeout(() => {
    arrowEl.classList.remove('is-toggle');
    state.arrowTimeoutId = null;
  }, 100);
}

function setArrow(state, arrowEl, direction, offsets) {
  if (!arrowEl) return;
  if (state.lastArrowDirection && state.lastArrowDirection !== direction) {
    toggleArrowFade(state, arrowEl);
  }
  arrowEl.textContent = direction === 'down' ? '▼' : '▲';
  arrowEl.style.transform = direction === 'down'
    ? `translateY(${offsets.down}px)`
    : `translateY(${offsets.up}px)`;
  state.lastArrowDirection = direction;
}

export function animateNumber(valueEl, nextValue, options = {}) {
  if (!valueEl) return;
  const state = getState(valueEl);
  const {
    format = (val) => String(val),
    durationMs = 200,
    arrowEl = null,
    arrowOffsets = { up: -2, down: 2 },
  } = options;

  if (nextValue === null || nextValue === undefined || !Number.isFinite(nextValue)) {
    valueEl.textContent = '--';
    state.lastValue = null;
    return;
  }

  const to = Number(nextValue);
  if (state.lastValue === null || !Number.isFinite(state.lastValue)) {
    valueEl.textContent = format(to);
    state.lastValue = to;
    if (arrowEl && !state.lastArrowDirection) {
      setArrow(state, arrowEl, 'up', arrowOffsets);
    }
    return;
  }

  if (Math.abs(state.lastValue - to) < 1e-9) {
    valueEl.textContent = format(to);
    return;
  }

  const from = state.lastValue;
  setArrow(state, arrowEl, to < from ? 'down' : 'up', arrowOffsets);

  if (state.animId) {
    cancelAnimationFrame(state.animId);
    state.animId = null;
  }
  const start = performance.now();
  const step = (now) => {
    const t = Math.min((now - start) / durationMs, 1);
    const eased = 1 - Math.pow(1 - t, 3);
    const value = from + (to - from) * eased;
    valueEl.textContent = format(value);
    if (t < 1) {
      state.animId = requestAnimationFrame(step);
    } else {
      state.animId = null;
      state.lastValue = to;
    }
  };
  state.animId = requestAnimationFrame(step);
}
