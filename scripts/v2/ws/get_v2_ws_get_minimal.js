#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");

const SERVER = "ws://103.231.13.190:9022";
const SECRET_PATH = path.resolve(process.cwd(), "keysecret");
const INTERVAL_MS = 200;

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

function start() {
  const secret = loadSecret(SECRET_PATH);
  const ws = new WebSocket(SERVER);

  let lastRespAt = null;
  let responseNo = 0;
  let sendTimer = null;

  ws.addEventListener("open", () => {
    sendTimer = setInterval(() => {
      ws.send(JSON.stringify({ auth: secret }));
    }, INTERVAL_MS);
  });

  ws.addEventListener("message", (event) => {
    responseNo += 1;
    const now = Date.now();
    const delta = lastRespAt == null ? null : now - lastRespAt;
    lastRespAt = now;
    console.log(`第 ${responseNo} 次请求${formatDelta(delta)}`);
    console.log(event.data.toString());
  });

  ws.addEventListener("close", () => {
    if (sendTimer) {
      clearInterval(sendTimer);
      sendTimer = null;
    }
    console.error("[ws] closed");
  });

  ws.addEventListener("error", (err) => {
    console.error("[ws] error", err);
  });
}

start();
