// 外への通信の見張り(箱の中の node 用、記録が主): 許した宛先以外は止めて記録する。NODE_OPTIONS=--import で子の node にも効く。
// node を通らない通信(組み込みの TLS 道具など)は、外側の箱(start.sh のネットワーク名前空間)が止めて dnslog.py・sniff.py が記録する
import { syncBuiltinESMExports } from "node:module";
import net from "node:net";
import dns from "node:dns";
import fs from "node:fs";
import cp from "node:child_process";
const LOG = process.env.NETGUARD_LOG || "/tmp/netguard.log";
const ALLOW = new Set((process.env.NETGUARD_ALLOW || "").split(",").map(s => s.trim().toLowerCase()).filter(Boolean));
const LOOP = new Set(["localhost", "127.0.0.1", "::1", "0.0.0.0", "::"]);
const ok = h => { h = String(h || "localhost").toLowerCase().replace(/^\[|\]$/g, ""); return LOOP.has(h) || h.startsWith("127.") || ALLOW.has(h); };
const rec = (kind, host, port, allowed) => { try { fs.appendFileSync(LOG, JSON.stringify({ t: Date.now(), pid: process.pid, kind, host: String(host), port: port ?? null, allowed }) + "\n"); } catch {} };
const origConnect = net.Socket.prototype.connect;
net.Socket.prototype.connect = function (...args) {
  let o = args[0];
  if (Array.isArray(o)) o = o[0];
  let host, port;
  if (o && typeof o === "object") { if (o.path) return origConnect.apply(this, args); host = o.host; port = o.port; }
  else { port = args[0]; host = typeof args[1] === "string" ? args[1] : "localhost"; }
  const a = ok(host); rec("connect", host, port, a);
  if (!a) { const err = new Error(`netguard: blocked ${host}:${port}`); err.code = "ENETGUARD"; process.nextTick(() => this.destroy(err)); return this; }
  return origConnect.apply(this, args);
};
const wrapLookup = (orig, isPromise) => function (host, ...rest) {
  const a = ok(host); rec("dns", host, null, a);
  if (!a) { const err = Object.assign(new Error(`netguard: blocked dns ${host}`), { code: "ENOTFOUND" }); if (isPromise) return Promise.reject(err); const cb = rest.find(x => typeof x === "function"); if (cb) { process.nextTick(cb, err); return; } throw err; }
  return orig.call(this, host, ...rest);
};
dns.lookup = wrapLookup(dns.lookup, false);
dns.promises.lookup = wrapLookup(dns.promises.lookup, true);
for (const k of ["resolve", "resolve4", "resolve6", "resolveAny"]) { if (dns[k]) dns[k] = wrapLookup(dns[k], false); if (dns.promises[k]) dns.promises[k] = wrapLookup(dns.promises[k], true); }
for (const k of ["spawn", "execFile", "exec", "fork"]) { const o = cp[k]; cp[k] = function (cmd, ...r) { rec("spawn", String(cmd).slice(0, 120), null, true); return o.call(this, cmd, ...r); }; }
syncBuiltinESMExports(); // 名前で取り込んだ形(import { lookup } from "node:dns" など)にも効かせる
