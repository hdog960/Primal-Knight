'use strict';
// Dec 2026: every 25 waves cleared in a tier is a checkpoint (on top of the named
// waystones), earned only from the saved best cleared wave. Skipped waves stay skipped.
const assert = require('node:assert/strict');
const fs = require('node:fs'), vm = require('node:vm');
const game = fs.readFileSync('game.js', 'utf8');
class El { constructor(id) { Object.assign(this, { id, dataset: {}, style: {}, listeners: {}, hidden: false, innerHTML: '', textContent: '', className: '', width: 960, height: 540, classList: { add() {}, remove() {}, toggle() {} } }); }
  getContext() { return new Proxy({ createLinearGradient() { return { addColorStop() {} }; } }, { get(o, k) { return o[k] || (() => {}); }, set(o, k, v) { o[k] = v; return true; } }); }
  addEventListener(k, fn) { this.listeners[k] = fn; } querySelectorAll() { return []; } querySelector() { return null; } setAttribute() {} }
const store = Object.create(null), nodes = new Map(), el = id => nodes.get(id) || (nodes.set(id, new El(id)), nodes.get(id));
class Image { constructor() { this.complete = true; this.naturalWidth = 120; this.naturalHeight = 120; } }
const sandbox = { Math, Date, Image, Blob, console, confirm() { return true; },
  window: { __PK_TEST__: true, addEventListener() {}, matchMedia() { return { matches: false }; } },
  document: { hidden: false, getElementById: el, querySelectorAll() { return []; }, addEventListener() {} },
  localStorage: { getItem: k => (Object.hasOwn(store, k) ? store[k] : null), setItem: (k, v) => { store[k] = String(v); }, removeItem: k => { delete store[k]; } },
  performance: { now() { return 1000; } }, setTimeout() { return 0; }, clearTimeout() {}, requestAnimationFrame() {},
  URL: { createObjectURL() { return 'blob:test'; }, revokeObjectURL() {} } };
vm.runInNewContext(game, sandbox, { filename: 'game.js' });
const h = sandbox.window.__PK_TEST_TOOLS__, p = h.p(), r = h.run();
const list = tier => Array.from(h.earnedWaystones(tier));

p.unlockedTier = 3;
p.bestByTier = { 1: 24 };
assert.deepEqual(list(1), [1], 'Wave 24 cleared: no checkpoint yet');
assert.equal(h.startWaveForTier(1), 1);

p.bestByTier[1] = 25;
assert.deepEqual(list(1), [1, 25], 'Clearing wave 25 earns the first checkpoint');

p.bestByTier[1] = 137;
assert.deepEqual(list(1), [1, 25, 50, 75, 100, 125], 'One checkpoint per 25 cleared waves');
assert.equal(h.startWaveForTier(1), 125, 'Sieges start at the deepest checkpoint by default');

// Named waystones still count, and the two lists merge without duplicates.
p.bestByTier[2] = 260; p.milestones['2:250'] = true; p.milestones['2:100'] = true;
const two = list(2);
assert.equal(two.at(-1), 250); assert.equal(new Set(two).size, two.length, 'No duplicate checkpoints');
assert.equal(two.length, 1 + 10, 'Waves 25…250 (10 checkpoints) plus wave 1');

// Locked tiers and unearned depths never produce checkpoints.
p.bestByTier[5] = 900;
assert.deepEqual(list(5), [], 'Locked tier: none');
assert.equal(h.selectEarnedWaystone(1, 150), false, 'Cannot pick an unearned depth');
assert.equal(h.selectFrontierTier(1), true);
assert.equal(h.selectEarnedWaystone(1, 50), true, 'Any earned checkpoint can be chosen');
assert.equal(h.startWaveForTier(1), 50);
h.resetWaystoneNavigation();

// The navigator shows named waystones and only the four deepest checkpoints.
p.bestByTier[1] = 1010; p.milestones['1:1000'] = true; p.milestones['1:500'] = true;
const html = h.renderWaystoneNavigator(1);
const shown = [...html.matchAll(/data-waystone-wave="(\d+)"/g)].map(m => +m[1]);
assert.deepEqual(shown, [100, 250, 500, 925, 950, 975, 1000], 'Landmark waystone depths plus the deepest four checkpoints, not 40 buttons');
assert(html.includes('CHECKPOINT · EVERY 25 WAVES') && html.includes('NAMED WAYSTONE'));

// A real siege starts at the checkpoint and skipped waves give nothing.
const clearsBefore = p.uniqueClears, xpBefore = p.xp, levelBefore = p.level;
assert(h.enterSiege(), 'Siege starts');
assert.equal(r.wave, 1000, 'Starts at the deepest checkpoint');
assert.equal(p.uniqueClears, clearsBefore, 'No free first clears for skipped waves');
assert(p.level === levelBefore && p.xp === xpBefore, 'No free XP for skipped waves');
assert(!Object.hasOwn(p, 'checkpoints'), 'No new save field: earned from bestByTier');
console.log('PASS: checkpoints every 25 waves');
