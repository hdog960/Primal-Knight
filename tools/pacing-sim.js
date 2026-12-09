#!/usr/bin/env node
'use strict';
/* Pacing simulator: plays the real game engine headless with a greedy bot and
 * reports how long (in real combat time) it takes to reach each tier.
 *
 *   node tools/pacing-sim.js [hours=20] [seed=15411] [passive=hunter]
 *
 * Bot policy: spend skill points, then buy the cheapest useful upgrade in every
 * currency until nothing is affordable; always push the highest unlocked tier;
 * fight until the wall falls (or a 30-minute siege cap). Not a human player:
 * use it to compare curves before/after balance changes, not as a promise.
 */
const fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const root = path.resolve(__dirname, '..');
const game = fs.readFileSync(process.env.PK_GAME || path.join(root, 'game.js'), 'utf8');
const HOURS = Number(process.argv[2] || 20), SEED = Number(process.argv[3] || 15411), PASSIVE = process.argv[4] || 'hunter';

class El {
  constructor(id) { Object.assign(this, { id, dataset: {}, style: {}, listeners: {}, hidden: false, disabled: false, innerHTML: '', textContent: '', className: '', scrollTop: 0, width: 960, height: 540, classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } } }); }
  getContext() { return new Proxy({ createLinearGradient() { return { addColorStop() {} }; } }, { get(o, k) { return o[k] || (() => {}); }, set(o, k, v) { o[k] = v; return true; } }); }
  addEventListener(k, fn) { this.listeners[k] = fn; } querySelectorAll() { return []; } querySelector() { return null; }
  setAttribute() {} removeAttribute() {} appendChild() {} focus() {} scrollIntoView() {} getBoundingClientRect() { return { x: 0, y: 0, width: 960, height: 540 }; }
}
function world(seed0) {
  let seed = seed0 >>> 0; const random = Object.create(Math);
  random.random = () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; };
  const nodes = new Map(), el = id => nodes.get(id) || (nodes.set(id, new El(id)), nodes.get(id));
  class Image { constructor() { this.complete = true; this.naturalWidth = 120; this.naturalHeight = 120; this.src = ''; } }
  const store = Object.create(null);
  const sandbox = { Math: random, Date, Image, Blob, console: { log() {}, warn() {}, error() {} }, confirm() { return true; },
    window: { __PK_TEST__: true, addEventListener() {}, matchMedia() { return { matches: false }; } },
    document: { hidden: false, getElementById: el, querySelectorAll() { return []; }, querySelector() { return null; }, addEventListener() {}, createElement: () => new El('x') },
    localStorage: { getItem(k) { return Object.hasOwn(store, k) ? store[k] : null; }, setItem(k, v) { store[k] = String(v); }, removeItem(k) { delete store[k]; } },
    performance: { now() { return 1000; } }, setTimeout() { return 0; }, clearTimeout() {}, requestAnimationFrame() {},
    URL: { createObjectURL() { return 'blob:test'; }, revokeObjectURL() {} } };
  vm.runInNewContext(game, sandbox, { filename: 'game.js' });
  return sandbox.window.__PK_TEST_TOOLS__;
}

const h = world(SEED), p = h.p(), r = h.run();
const SKILLS = ['aim', 'quiver', 'focus', 'double', 'stone', 'bulwark', 'ward', 'fortune', 'wisdom', 'penetrate', 'spark', 'ember', 'mend', 'laststand', 'midas', 'prosperity', 'storm', 'tempest', 'frost', 'hail', 'inferno', 'thorns', 'scavenger', 'salvage'];
const TRAIN = ['power', 'haste', 'fort', 'crit', 'critDmg', 'pierce', 'regen', 'multishot', 'boss', 'resist', 'gold', 'essence', 'xp', 'shock'];
const STATIONS = ['ballista', 'thunder', 'cryo', 'gravity', 'midas'];
const RESEARCH = ['calibration', 'masonry', 'studies', 'bounties', 'interest', 'discount', 'distillation', 'almanac', 'attunement', 'excavation'];

function spendAll() {
  if (h.chooseCombatPassive) try { h.action('passive:' + PASSIVE); } catch (e) {}
  for (let guard = 0; guard < 60 && p.points > 0; guard++) {
    const id = SKILLS.find(s => (p.skills[s] || 0) < 5); if (!id) break; h.action('skill:' + id);
  }
  // Buy one rank at a time, always the cheapest affordable option per currency.
  const buyLoop = (ids, prefix, currency, quote) => {
    for (let guard = 0; guard < 3000; guard++) {
      let best = null;
      for (const id of ids) { const q = quote(id); if (q != null && q <= p[currency] && (!best || q < best.q)) best = { id, q }; }
      if (!best) break;
      const before = p[currency]; h.action(prefix + best.id); if (p[currency] === before) break;
    }
  };
  const tools = h;
  buyLoop(TRAIN, 'train:', 'essence', id => tools.trainQuote ? tools.trainQuote(id) : null);
  buyLoop(STATIONS, 'station:', 'gold', id => tools.stationQuote ? tools.stationQuote(id) : null);
  buyLoop(RESEARCH, 'research:', 'knowledge', id => tools.researchQuote ? tools.researchQuote(id) : null);
  if (tools.workshopQuote) buyLoop(['might', 'bastion', 'tempo'], 'workshop:', 'gold', id => tools.workshopQuote(id));
  // Gear: enhance equipped items with leftover gold.
  for (let guard = 0; guard < 400; guard++) {
    const eq = Object.values(p.equipped || {}).map(id => p.inventory.find(g => g.id === id)).filter(g => g && g.plus < 50);
    const g = eq.sort((a, b) => a.plus - b.plus)[0]; if (!g) break;
    const before = p.gold; h.action('enhance:' + g.id); if (p.gold === before) break;
  }
  for (let guard = 0; guard < 200; guard++) {
    const before = p.sigils;
    for (const id of ['siegebreaker', 'guardianOath', 'goldenTouch']) h.action('legacy:' + id);
    for (const id of ['vanguard', 'bastion', 'sunder', 'epoch', 'volley']) h.action('ascension:' + id);
    if (p.sigils === before) break;
  }
}

const limit = HOURS * 3600, tierAt = { 1: 0 }, sieges = [];
let lastTier = p.unlockedTier;
while (p.battleSeconds < limit) {
  spendAll();
  if (h.selectFrontierTier) h.selectFrontierTier(p.unlockedTier);
  const startSec = p.battleSeconds, tier = p.unlockedTier;
  if (!h.enterSiege()) { console.error('could not enter siege'); break; }
  r.speed = Number(process.env.PK_SPEED || 1); // keep 1×: battle time is counted unscaled
  let ticks = 0;
  while (r.phase !== 'fallen' && r.phase !== 'ready' && ticks < 1200 * Number(process.env.PK_SIEGE_CAP_MIN || 30) && p.battleSeconds - startSec < 60 * Number(process.env.PK_SIEGE_CAP_MIN || 30)) {
    if (r.phase === 'intermission' && p.points > 0) spendAll();
    h.tick(0.05); ticks++;
  }
  if (r.phase !== 'fallen' && r.phase !== 'ready') h.retreatFromSiege();
  else if (r.phase === 'fallen' && h.showLobby) { try { h.retreatFromSiege(); } catch (e) {} }
  sieges.push({ tier: r.tier, wave: r.wave, min: (p.battleSeconds - startSec) / 60 });
  if (process.env.PK_PROGRESS) console.log('SIEGE', JSON.stringify({ h: +(p.battleSeconds / 3600).toFixed(2), tier: r.tier, wave: r.wave, min: +((p.battleSeconds - startSec) / 60).toFixed(1), unlocked: p.unlockedTier, level: p.level, ticks }));
  if (p.unlockedTier > lastTier) { for (let t = lastTier + 1; t <= p.unlockedTier; t++) tierAt[t] = p.battleSeconds / 3600; lastTier = p.unlockedTier; }
}
const hrs = p.battleSeconds / 3600;
const avgSiege = sieges.reduce((a, s) => a + s.min, 0) / Math.max(1, sieges.length);
const result = {
  seed: SEED, passive: PASSIVE, hours: +hrs.toFixed(2), sieges: sieges.length, avgSiegeMin: +avgSiege.toFixed(1),
  unlockedTier: p.unlockedTier, level: p.level,
  tierUnlockHours: Object.fromEntries(Object.entries(tierAt).map(([t, x]) => [t, +x.toFixed(2)])),
  bestByTier: p.bestByTier,
  banked: { gold: Math.round(p.gold), essence: Math.round(p.essence), knowledge: Math.round(p.knowledge), sigils: Math.round(p.sigils) },
  lastSieges: sieges.slice(-4).map(s => `T${s.tier} w${s.wave} ${s.min.toFixed(1)}m`)
};
console.log(JSON.stringify(result));
