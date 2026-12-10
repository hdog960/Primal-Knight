'use strict';
// Save & Sync (Dec 2026): transfer codes and the cloud sync rules, on the real engine.
// The cloud is a fake in-memory iCloud slot shaped like PKPlatform.cloud in the native app.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const code = fs.readFileSync('game.js', 'utf8');
const SAVE = 'primal_knight_onslaught_save_v1';

function world(store = new Map(), cloud = null) {
  class Element {
    constructor(id) { this.id = id; this.style = {}; this.dataset = {}; this.classList = { add() {}, remove() {}, toggle() {}, contains() { return false; } }; this.innerHTML = ''; this.textContent = ''; this.hidden = false; this.listeners = {}; this.width = 960; this.height = 540; this.value = ''; }
    getContext() { return new Proxy({ createLinearGradient() { return { addColorStop() {} }; } }, { get(o, k) { return o[k] || (() => {}); }, set(o, k, v) { o[k] = v; return true; } }); }
    addEventListener(t, cb) { this.listeners[t] = cb; } querySelectorAll() { return []; } querySelector() { return null; }
  }
  const nodes = new Map(), el = id => nodes.get(id) || (nodes.set(id, new Element(id)), nodes.get(id));
  const confirms = [];
  const sandbox = {
    Image: class { constructor() { this.complete = true; this.naturalWidth = 120; this.naturalHeight = 120; } },
    document: { getElementById: el, querySelectorAll: () => [], addEventListener() {}, body: null, hidden: false },
    window: { __PK_TEST__: true, addEventListener() {}, PKPlatform: cloud ? { event() {}, cloud } : undefined },
    localStorage: { getItem: k => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: k => store.delete(k), key: i => [...store.keys()][i], get length() { return store.size; } },
    navigator: {}, Math, Date, setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, requestAnimationFrame() {},
    performance: { now: () => 1000 }, console: { log() {}, warn() {}, error() {} }, confirm: m => { confirms.push(m); return true; },
    Blob, Response, TextEncoder, TextDecoder, CompressionStream, DecompressionStream, btoa, atob, Uint8Array, Promise,
    URL: { createObjectURL() { return 'blob:x'; }, revokeObjectURL() {} }
  };
  vm.runInNewContext(code, sandbox, { filename: 'game.js' });
  return { h: sandbox.window.__PK_TEST_TOOLS__, store, confirms, el };
}
const fakeCloud = (initial = null) => {
  const c = { slot: initial, puts: 0, gets: 0, fail: false, name: 'iCloud',
    get() { c.gets++; return c.fail ? Promise.reject(new Error('offline')) : Promise.resolve(c.slot); },
    put(raw) { c.puts++; if (c.fail) return Promise.reject(new Error('offline')); c.slot = raw; return Promise.resolve(); } };
  return c;
};

(async () => {
  // ---- transfer codes ------------------------------------------------------------------
  const a = world();
  const ap = a.h.p();
  ap.level = 77; ap.unlockedTier = 5; ap.bestByTier = { 1: 900, 2: 400 }; ap.gold = 123456;
  const transfer = await a.h.encodeTransferCode();
  assert(/^PKSAVE1-z[A-Za-z0-9_-]+$/.test(transfer), 'Compressed transfer code, one line of URL-safe text');
  assert(transfer.length < JSON.stringify(ap).length, 'Compression keeps the code shorter than the save');
  const b = world();
  const inspected = await b.h.decodeTransferCode('Here is my save:\n' + transfer.slice(0, 40) + '\n' + transfer.slice(40) + '  ');
  assert.equal(inspected.data.level, 77, 'A code survives a message wrapper and line breaks');
  assert.equal(inspected.data.unlockedTier, 5);
  assert(/IMPORT PREVIEW/.test(inspected.summary), 'Loading shows the same preview as a backup file');
  await assert.rejects(b.h.decodeTransferCode('hello'), /No Primal Knight transfer code/);
  const damaged = transfer.slice(0, 60) + (transfer[60] === 'A' ? 'B' : 'A') + transfer.slice(61);
  await assert.rejects(b.h.decodeTransferCode(damaged), 'A damaged code never loads');
  await assert.rejects(b.h.decodeTransferCode(transfer.slice(0, transfer.length - 30)), 'A truncated code never loads');

  // ---- decision rules ------------------------------------------------------------------
  const D = a.h.cloudDecision;
  assert.equal(D('L', null, null), 'push', 'Empty cloud: upload');
  assert.equal(D('L', 'L', null), 'same');
  assert.equal(D('L', 'R', 'L'), 'pull', 'Only the cloud changed: take it');
  assert.equal(D('L', 'R', 'R'), 'push', 'Only this device changed: upload');
  assert.equal(D('L', 'R', 'X'), 'conflict', 'Both changed: the player chooses');
  assert.equal(D('L', 'R', null), 'conflict', 'First sync with a different cloud save: the player chooses');

  // ---- website: no cloud ---------------------------------------------------------------
  assert.equal(await a.h.cloudSync(), 'off', 'No cloud on the website: sync is off');
  assert(/arrives with the App Store version/.test(a.h.renderSaveTransferPanel()), 'Settings explains iCloud comes with the app');
  assert(/SEND SAVE TO ANOTHER DEVICE/.test(a.h.renderSaveTransferPanel()) && /LOAD SAVE FROM ANOTHER DEVICE/.test(a.h.renderSaveTransferPanel()));

  // ---- native: first push, then steady state ---------------------------------------------
  const cloud = fakeCloud();
  const phone = world(new Map(), cloud);
  phone.h.p().level = 40;
  assert.equal(await phone.h.cloudSync(), 'push', 'First sync uploads');
  assert(cloud.slot && JSON.parse(cloud.slot).format === 'primal-knight-verified-v1', 'The cloud holds a verified backup');
  assert.equal(await phone.h.cloudSync(), 'same', 'Nothing changed: nothing to do');
  phone.h.p().level = 41;
  assert.equal(await phone.h.cloudSync(), 'push', 'Local progress uploads');

  // ---- a second device: new install with an existing cloud save asks first -------------------
  const ipad = world(new Map(), cloud);
  assert.equal(await ipad.h.cloudSync(), 'conflict', 'A fresh install never silently replaces or overwrites');
  const conflict = ipad.h.cloudState().conflict;
  assert.equal(conflict.remote.level, 41);
  assert(/USE ICLOUD SAVE/.test(ipad.h.renderSaveTransferPanel()) && /KEEP THIS DEVICE/.test(ipad.h.renderSaveTransferPanel()));
  await ipad.h.cloudResolve('remote');
  assert.equal(ipad.h.p().level, 41, 'Choosing the iCloud save loads it');
  assert.equal(ipad.confirms.length, 1, 'With a preview confirmation');
  assert(ipad.store.has('primal_knight_onslaught_pre_import_backup_v1'), 'A recovery copy of the replaced save is kept');

  // ---- progress made on the iPad flows to the phone ---------------------------------------
  ipad.h.p().level = 55;
  assert.equal(await ipad.h.cloudSync(), 'push');
  phone.h.setRunPhase('fighting');
  assert.equal(await phone.h.cloudSync(), 'deferred', 'Never replaced mid-siege');
  assert.equal(phone.h.p().level, 41);
  phone.h.setRunPhase('ready');
  assert.equal(await phone.h.cloudSync(), 'pull', 'Applied once the siege is over');
  assert.equal(phone.h.p().level, 55, 'The phone now has the iPad progress');

  // ---- both changed: keep this device ---------------------------------------------------
  phone.h.p().level = 60; await phone.h.cloudSync();           // phone uploads 60
  ipad.h.p().gold = 999999;                                    // iPad changed too, without syncing
  assert.equal(await ipad.h.cloudSync(), 'conflict');
  await ipad.h.cloudResolve('local');
  assert.equal(JSON.parse(JSON.parse(cloud.slot).raw).gold, 999999, 'Keeping this device uploads it');

  // ---- failures never touch the local save ------------------------------------------------
  const before = JSON.stringify(phone.h.p());
  cloud.fail = true;
  assert.equal(await phone.h.cloudSync(), 'error', 'Offline: reported, not fatal');
  assert(/sync failed/.test(phone.h.renderSaveTransferPanel()));
  cloud.fail = false;
  cloud.slot = '{"format":"primal-knight-verified-v1","schema":1,"raw":"{}","digest":"bad"}';
  assert.equal(await phone.h.cloudSync(), 'error', 'A damaged cloud copy is rejected');
  const after = JSON.parse(JSON.stringify(phone.h.p()));
  assert.equal(after.level, JSON.parse(before).level, 'Local save untouched by failures');

  console.log('PASS: transfer codes and cloud sync');
})().catch(e => { console.error(e); process.exit(1); });
