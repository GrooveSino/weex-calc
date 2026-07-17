#!/usr/bin/env node

const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const sqlite3 = require('sqlite3').verbose();

const CONFIG_PATH = process.env.CONFIG_PATH || path.join(__dirname, 'config.json');

function loadConfig(configPath) {
  const raw = fs.readFileSync(configPath, 'utf-8');
  return JSON.parse(raw);
}

function normalizePrice(value) {
  if (value === null || value === undefined) return null;
  const cleaned = String(value).replace(/,/g, '').trim();
  const num = Number(cleaned);
  return Number.isFinite(num) ? num : null;
}

function normalizeTimestamp(payload) {
  const tsMs = payload.ts_ms ?? payload.ts ?? Date.now();
  const num = Number(tsMs);
  if (!Number.isFinite(num)) return Date.now();
  if (num < 1e12) {
    return Math.round(num * 1000);
  }
  return Math.round(num);
}

function formatCSTIso(tsMs) {
  const shifted = new Date(tsMs + 8 * 60 * 60 * 1000);
  return shifted.toISOString().replace('Z', '+08:00');
}

function ensureSchema(db) {
  db.serialize(() => {
    db.run('PRAGMA journal_mode=WAL;');
    db.run('PRAGMA synchronous=NORMAL;');
    db.run(
      `CREATE TABLE IF NOT EXISTS ticks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT NOT NULL,
        price REAL NOT NULL,
        timestamp REAL NOT NULL,
        created_at TEXT NOT NULL,
        UNIQUE(symbol, timestamp)
      )`
    );
    db.run('CREATE INDEX IF NOT EXISTS idx_ticks_symbol_ts ON ticks(symbol, timestamp);');
    db.run('CREATE INDEX IF NOT EXISTS idx_ticks_timestamp ON ticks(timestamp);');
  });
}

const config = loadConfig(CONFIG_PATH);
const host = config.host || '127.0.0.1';
const port = config.port || 9001;
const dbPath = config.dbPath || 'data/weex.db';
const allowedSymbols = new Set((config.allowedSymbols || []).map((s) => String(s).toUpperCase()));
const logRequests = Boolean(config.logRequests);
const logEvery = Number.isFinite(config.logEvery) ? Number(config.logEvery) : 50;
const logMemory = Boolean(config.logMemory);
const accessToken = String(config.accessToken || '').trim();
const maxTickAgeHours = Number.isFinite(config.maxTickAgeHours) && config.maxTickAgeHours > 0
  ? Number(config.maxTickAgeHours)
  : 12;
const maxTickAgeMs = maxTickAgeHours * 60 * 60 * 1000;
const maxFutureSkewMs = Number.isFinite(config.maxFutureSkewSeconds) && config.maxFutureSkewSeconds >= 0
  ? Number(config.maxFutureSkewSeconds) * 1000
  : 5 * 60 * 1000;
const retentionDays = Number(config.retentionDays);
const retentionHours = Number.isFinite(config.retentionHours) && config.retentionHours > 0
  ? Number(config.retentionHours)
  : (Number.isFinite(retentionDays) && retentionDays > 0 ? retentionDays * 24 : maxTickAgeHours);
const retentionSeconds = retentionHours * 60 * 60;
const cleanupIntervalMs = Number.isFinite(config.cleanupIntervalMs) && config.cleanupIntervalMs > 0
  ? Number(config.cleanupIntervalMs)
  : 5 * 60 * 1000;

const db = new sqlite3.Database(dbPath);
ensureSchema(db);

const stats = {
  received: 0,
  written: 0,
  lastTick: null,
  lastError: null,
  totalRows: null,
  inFlightWrites: 0,
  droppedTooOld: 0,
  droppedFuture: 0,
  rejectedUnauthorized: 0,
  cleanupDeleted: 0,
  lastCleanupAt: null,
};

function logInfo(message) {
  console.log(`[dom-collector] ${message}`);
}

function logError(message) {
  console.error(`[dom-collector] ${message}`);
}

setInterval(() => {
  const last = stats.lastTick
    ? `${stats.lastTick.symbol}@${stats.lastTick.price}`
    : 'none';
  const total = stats.totalRows === null || stats.totalRows === undefined ? 'none' : stats.totalRows;
  let memoryInfo = '';
  if (logMemory) {
    const usage = process.memoryUsage();
    memoryInfo = ` rss_mb=${(usage.rss / 1024 / 1024).toFixed(1)} heap_mb=${(usage.heapUsed / 1024 / 1024).toFixed(1)}`;
  }
  logInfo(`received=${stats.received} written=${stats.written} inflight=${stats.inFlightWrites} total=${total} last=${last} error=${stats.lastError ?? 'none'}${memoryInfo}`);
}, 5000);

function getTotalRows(callback) {
  db.get('SELECT COUNT(*) AS count FROM ticks', (err, row) => {
    if (err) {
      stats.totalRows = null;
      callback(err, null);
      return;
    }
    const total = row ? Number(row.count) : 0;
    stats.totalRows = total;
    callback(null, total);
  });
}

function cleanupExpiredTicks() {
  if (retentionSeconds === null) return;
  const cutoff = Date.now() / 1000 - retentionSeconds;
  db.run('DELETE FROM ticks WHERE timestamp < ?', [cutoff], function (err) {
    stats.lastCleanupAt = Date.now();
    if (err) {
      stats.lastError = err.message;
      logError(`cleanup_failed: ${err.message}`);
      return;
    }
    if (this.changes > 0) {
      stats.cleanupDeleted += this.changes;
      logInfo(`cleanup_deleted=${this.changes} retention_hours=${retentionHours}`);
    }
  });
}

function writeTick(payload, callback) {
  const symbol = String(payload.symbol || '').toUpperCase().trim();
  const price = normalizePrice(payload.price);
  if (!symbol || price === null) {
    const err = new Error('invalid_payload');
    callback(err);
    return;
  }
  if (allowedSymbols.size && !allowedSymbols.has(symbol)) {
    const err = new Error('symbol_not_allowed');
    callback(err);
    return;
  }
  const tsMs = normalizeTimestamp(payload);
  const nowMs = Date.now();
  if (tsMs < nowMs - maxTickAgeMs) {
    stats.droppedTooOld += 1;
    callback(new Error('tick_too_old'));
    return;
  }
  if (tsMs > nowMs + maxFutureSkewMs) {
    stats.droppedFuture += 1;
    callback(new Error('tick_from_future'));
    return;
  }
  const tsSec = tsMs / 1000;
  const createdAt = formatCSTIso(tsMs);
  stats.inFlightWrites += 1;
  db.run(
    `INSERT OR IGNORE INTO ticks (symbol, price, timestamp, created_at)
     VALUES (?, ?, ?, ?)`
    ,
    [symbol, price, tsSec, createdAt],
    function (err) {
      stats.inFlightWrites = Math.max(0, stats.inFlightWrites - 1);
      if (err) {
        callback(err);
        return;
      }
      if (this.changes > 0) {
        stats.written += 1;
        if (logRequests || (logEvery > 0 && stats.written % logEvery === 0)) {
          logInfo(`written=${stats.written} last=${symbol}@${price}`);
        }
      }
      stats.lastTick = { symbol, price, ts_ms: tsMs };
      callback(null);
    }
  );
}

function isAuthorized(req) {
  return !accessToken || req.headers['x-collector-token'] === accessToken;
}

function sendJson(res, status, payload) {
  const data = JSON.stringify(payload);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(data),
    'Access-Control-Allow-Origin': '*',
  });
  res.end(data);
}

const server = http.createServer((req, res) => {
  if (req.method === 'OPTIONS') {
    res.writeHead(204, {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, X-Collector-Token',
    });
    res.end();
    return;
  }

  if (req.method === 'GET' && req.url === '/status') {
    if (!isAuthorized(req)) {
      stats.rejectedUnauthorized += 1;
      sendJson(res, 401, { ok: false, error: 'unauthorized' });
      return;
    }
    getTotalRows((err, totalRows) => {
      if (err) {
        logError(`count_failed: ${err.message}`);
      }
      sendJson(res, 200, {
        ok: true,
        dbPath,
        stats: {
          ...stats,
          totalRows: totalRows ?? stats.totalRows,
        },
      });
    });
    return;
  }

  if (req.method === 'POST' && req.url === '/tick') {
    if (!isAuthorized(req)) {
      stats.rejectedUnauthorized += 1;
      sendJson(res, 401, { ok: false, error: 'unauthorized' });
      return;
    }
    let body = '';
    req.on('data', (chunk) => {
      body += chunk;
      if (body.length > 1e6) {
        req.socket.destroy();
      }
    });
    req.on('end', () => {
      try {
        const payload = JSON.parse(body || '{}');
        stats.received += 1;
        writeTick(payload, (err) => {
          if (err) {
            stats.lastError = err.message;
            logError(`write_failed: ${err.message}`);
            sendJson(res, 400, { ok: false, error: err.message });
            return;
          }
          stats.lastError = null;
          sendJson(res, 200, { ok: true });
        });
      } catch {
        stats.lastError = 'invalid_json';
        logError('invalid_json');
        sendJson(res, 400, { ok: false, error: 'invalid_json' });
      }
    });
    return;
  }

  sendJson(res, 404, { ok: false, error: 'not_found' });
});

server.listen(port, host, () => {
  console.log(`[dom-collector] listening on http://${host}:${port}`);
  console.log(`[dom-collector] db: ${dbPath}`);
  console.log(`[dom-collector] max_tick_age: ${maxTickAgeHours} hours`);
  console.log(`[dom-collector] retention: ${retentionHours} hours`);
  console.log(`[dom-collector] auth: ${accessToken ? 'enabled' : 'disabled'}`);
  cleanupExpiredTicks();
  setInterval(cleanupExpiredTicks, cleanupIntervalMs);
});
