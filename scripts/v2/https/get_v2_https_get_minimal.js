#!/usr/bin/env node

const fs = require("node:fs");
const path = require("node:path");

const SERVER = "https://grve.me/api/minimal";
const SECRET_PATH = path.resolve(process.cwd(), "keysecret");
const INTERVAL_MS = 500;

function loadSecret(filePath) {
  const lines = fs
    .readFileSync(filePath, "utf-8")
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);
  if (!lines.length) {
    throw new Error("keysecret is empty");
  }
  return lines[0];
}

function formatDelta(deltaMs) {
  if (deltaMs == null) return "";
  return `  间隔: ${(deltaMs / 1000).toFixed(3)}s`;
}

async function fetchPayload(secret) {
  const res = await fetch(SERVER, {
    cache: "no-store",
    headers: { "X-Auth": secret },
  });
  if (!res.ok) {
    throw new Error(`http_${res.status}`);
  }
  return res.json();
}

async function main() {
  const secret = loadSecret(SECRET_PATH);
  let lastTs = null;
  let requestNo = 0;
  setInterval(async () => {
    requestNo += 1;
    const now = Date.now();
    const delta = lastTs == null ? null : now - lastTs;
    lastTs = now;
    try {
      const payload = await fetchPayload(secret);
      const status = payload.summary ? "ok" : "invalid";
      console.log(`第 ${requestNo} 次请求  状态: ${status}${formatDelta(delta)}`);
      if (status === "ok") {
        const s = payload.summary || {};
        console.log({
          beta_final: s.beta_final,
          beta_final_raw: s.beta_final_raw,
          confidence: s.confidence,
          epsilon_final: s.epsilon_final,
          sigma_final: s.sigma_final,
          ts_iso: s.ts_iso,
        });
      } else {
        console.log(payload);
      }
    } catch (err) {
      console.log(`第 ${requestNo} 次请求  状态: error${formatDelta(delta)}`);
      console.error(err);
    }
  }, INTERVAL_MS);
}

main();
