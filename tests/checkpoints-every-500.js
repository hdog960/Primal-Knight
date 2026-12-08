'use strict';
// Dec 2026: a checkpoint every 500 waves cleared in a tier, and nowhere else. Named
// waystones only count on that grid (100 and 250 are landmarks, not restart points).
// Earned only from the saved best cleared wave; skipped waves stay skipped.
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
p.bestByTier = { 1: 499 };
p.milestones['1:100'] = true; p.milestones['1:250'] = true;
assert.deepEqual(list(1), [1], 'Wave 499 cleared, even with the wave 100 and 250 waystones: no checkpoint yet');
assert.equal(h.startWaveForTier(1), 1, 'A loss before wave 500 restarts the tier from wave 1');

p.bestByTier[1] = 500;
assert.deepEqual(list(1), [1, 500], 'Clearing wave 500 earns the first checkpoint');

p.bestByTier[1] = 1737;
assert.deepEqual(list(1), [1, 500, 1000, 1500], 'One checkpoint per 500 cleared waves');
assert.equal(h.startWaveForTier(1), 1500, 'Sieges start at the deepest checkpoint by default');

// Named waystones on the grid merge without duplicates; off-grid ones never add restarts.
p.bestByTier[2] = 2600; p.milestones['2:2500'] = true; p.milestones['2:250'] = true; p.milestones['2:100'] = true;
const two = list(2);
assert.equal(two.at(-1), 2500); assert.equal(new Set(two).size, two.length, 'No duplicate checkpoints');
assert.deepEqual(two, [1, 500, 1000, 1500, 2000, 2500], 'Waves 500…2500 plus wave 1, nothing off the 500 grid');

// Locked tiers and unearned depths never produce checkpoints.
p.bestByTier[5] = 900;
assert.deepEqual(list(5), [], 'Locked tier: none');
assert.equal(h.selectEarnedWaystone(1, 2000), false, 'Cannot pick an unearned depth');
assert.equal(h.selectEarnedWaystone(1, 250), false, 'Cannot restart at an off-grid waystone');
assert.equal(h.selectFrontierTier(1), true);
assert.equal(h.selectEarnedWaystone(1, 1000), true, 'Any earned checkpoint can be chosen');
assert.equal(h.startWaveForTier(1), 1000);
h.resetWaystoneNavigation();

// The navigator shows named waystones and only the four deepest checkpoints.
p.bestByTier[1] = 6010; p.milestones['1:6000'] = true; p.milestones['1:4000'] = true; p.milestones['1:1000'] = true; p.milestones['1:500'] = true;
const html = h.renderWaystoneNavigator(1);
const shown = [...html.matchAll(/data-waystone-wave="(\d+)"/g)].map(m => +m[1]);
assert.deepEqual(shown, [500, 1000, 1500, 2500, 4000, 4500, 5000, 5500, 6000], 'Named waystones on the grid plus the deepest four checkpoints');
assert(html.includes('CHECKPOINT · EVERY 500 WAVES') && html.includes('NAMED WAYSTONE'));


// A real siege starts at the checkpoint and skipped waves give nothing.
const clearsBefore = p.uniqueClears, xpBefore = p.xp, levelBefore = p.level;
assert(h.enterSiege(), 'Siege starts');
assert.equal(r.wave, 6000, 'Starts at the deepest checkpoint');
assert.equal(p.uniqueClears, clearsBefore, 'No free first clears for skipped waves');
assert(p.level === levelBefore && p.xp === xpBefore, 'No free XP for skipped waves');
assert(!Object.hasOwn(p, 'checkpoints'), 'No new save field: earned from bestByTier');
console.log('PASS: checkpoints every 500 waves');
