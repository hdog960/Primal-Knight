'use strict';
// Progression model: plays the real engine (game.js in a sandbox) along one build path
//   s = 0 fresh save · s = 1 midgame build · s = 2 every capped upgrade maxed
// and measures what that build can do and earn. Analysis only; run from the repo root.
//
//   node tools/progression-model.js gates            s needed to clear each tier's gate wave
//   node tools/progression-model.js deep             s needed to clear each tier's wave 10,000
//   node tools/progression-model.js economy [ss]     per stage: unlocked tier, income, upgrade cost, hours
//
// Knobs for tuning experiments can be injected with PK_KNOBS='{"tierMul":[...],"deep":[...]}'
// (multiplies tierThreat per tier / replaces deepWavePressure) without editing game.js.
const fs = require('fs'), vm = require('vm'), path = require('path');
const ROOT = path.resolve(__dirname, '..');
const SRC = fs.readFileSync(process.env.PK_GAME || path.join(ROOT, 'game.js'), 'utf8');
const KNOBS = JSON.parse(process.env.PK_KNOBS || '{}');
KNOBS.tierMul = KNOBS.tierMul || Array(30).fill(1);

function table(name) { // evaluate a literal data table from game.js
  const i = SRC.indexOf('const ' + name + '=');
  let j = SRC.indexOf('=', i) + 1, depth = 0, k = j;
  for (; k < SRC.length; k++) {
    const c = SRC[k];
    if (c === '[' || c === '{') depth++;
    else if (c === ']' || c === '}') { depth--; if (depth === 0) { k++; break; } }
  }
  return eval('(' + SRC.slice(j, k) + ')');
}
const CAPS = {
  training: Object.fromEntries(table('training').map(r => [r[0], r[5]])),
  stations: Object.fromEntries(table('stationData').map(r => [r[0], r[6]])),
  research: Object.fromEntries(table('research').map(r => [r[0], r[5]])),
  legacy: Object.fromEntries(table('legacyPaths').map(r => [r[0], r[4]])),
  ascension: Object.fromEntries(table('ascensionPaths').map(r => [r[0], r[4]])),
  sovereignOaths: Object.fromEntries(table('sovereignOaths').map(r => [r[0], r[4]])),
  skills: Object.fromEntries(Object.values(table('skills')).flat().map(r => [r[0], 5]))
};

function patchedCode() {
  let code = SRC;
  code = code.replace('function tierThreat(tier){',
    'function tierThreat(tier){return __tierThreatBase(tier)*((__K.tierMul||[])[Math.max(1,Math.min(30,Math.round(Number(tier)||1)))-1]||1);}\nfunction __tierThreatBase(tier){');
  code = code.replace('const deepWavePressure=[', 'const deepWavePressure=__K.deep||[');
  // the same per-tier multiplier also scales enemy damage to the wall
  code = code.replace('*(1+(run.tier-1)*.25)*tierStrengthOf(run.tier)*', '*(1+(run.tier-1)*.25)*tierStrengthOf(run.tier)*((__K.atk!==false&&(__K.tierMul||[])[run.tier-1])||1)*');
  return code;
}
const CODE = patchedCode();

function createWorld(seedValue = 117) {
  let seed = seedValue >>> 0;
  const seededMath = Object.create(Math);
  seededMath.random = () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; };
  class Element {
    constructor(id) { this.id = id; this.style = {}; this.dataset = {}; this.className = ''; this.classList = { add() {}, remove() {}, toggle() {}, contains() { return false; } }; this.innerHTML = ''; this.textContent = ''; this.disabled = false; this.hidden = false; this.listeners = {}; this.width = 960; this.height = 540; }
    getContext() { return new Proxy({ createLinearGradient() { return { addColorStop() {} }; } }, { get(o, k) { return o[k] || (() => {}); }, set(o, k, v) { o[k] = v; return true; } }); }
    addEventListener(t, cb) { this.listeners[t] = cb; }
    querySelectorAll() { return []; } querySelector() { return null; }
  }
  const nodes = new Map(), el = id => nodes.get(id) || (nodes.set(id, new Element(id)), nodes.get(id));
  class FakeImage { constructor() { this.complete = true; this.naturalWidth = 120; this.naturalHeight = 120; this.src = ''; } }
  const sandbox = {
    __K: KNOBS, Image: FakeImage, document: { getElementById: el, querySelectorAll: () => [], addEventListener() {}, body: null },
    window: { __PK_TEST__: true, addEventListener() {} }, localStorage: { getItem() { return null; }, setItem() {} },
    Math: seededMath, Date, setTimeout: () => 0, clearTimeout() {}, requestAnimationFrame() {},
    performance: { now: () => 1000 }, console: { log() {}, warn() {}, error() {} }, confirm() { return true; }, Blob,
    URL: { createObjectURL() { return 'blob:test'; }, revokeObjectURL() {} }
  };
  vm.runInNewContext(CODE, sandbox, { filename: 'game.js' });
  return sandbox.window.__PK_TEST_TOOLS__;
}

// ---- the build path -------------------------------------------------------------
const MID = {
  training: { power: 300, haste: 170, fort: 450, crit: 110, critDmg: 110, pierce: 100, regen: 100, resist: 100, multishot: 24, range: 100, boss: 100, shock: 45, gold: 150, essence: 120, xp: 120, loot: 40 },
  ascension: { vanguard: 3, bastion: 3 },
  skills: { aim: 5, quiver: 5, penetrate: 3, double: 3, focus: 3, stone: 5, mend: 3, ward: 3, bulwark: 3, fortune: 3 },
  stations: { ballista: 20, thunder: 10, cryo: 10, gravity: 10, midas: 10 },
  research: { calibration: 10, masonry: 10, attunement: 6, interest: 10, studies: 10, bounties: 10, distillation: 6, almanac: 6, discount: 8, fusion: 6, appraisal: 6, excavation: 10 },
  legacy: { siegebreaker: 10, guardianOath: 10, goldenTouch: 5 },
  sovereignOaths: {},
  level: 180, rarity: 4, plus: 12
};
function stageAt(s) { // ranks for every upgrade at path position s
  const out = {};
  for (const cat of Object.keys(CAPS)) {
    out[cat] = {};
    for (const id of Object.keys(CAPS[cat])) {
      const mid = Math.min(CAPS[cat][id], MID[cat]?.[id] || 0), max = CAPS[cat][id];
      out[cat][id] = Math.round(s <= 1 ? mid * s : mid + (max - mid) * (s - 1));
    }
  }
  out.level = Math.max(1, Math.round(s <= 1 ? 1 + (MID.level - 1) * s : MID.level + (1000 - MID.level) * (s - 1)));
  out.rarity = Math.round(s <= 1 ? MID.rarity * s : MID.rarity + 4 * (s - 1));
  out.plus = Math.round(s <= 1 ? MID.plus * s : MID.plus + 38 * (s - 1));
  return out;
}
const SLOTS = ['amulet', 'chest', 'helm', 'legs', 'boots', 'gauntlets', 'ring1', 'ring2', 'ring3', 'ring4'];
function applyStage(h, s, tier = 1) {
  const p = h.p(), st = stageAt(s);
  for (const cat of Object.keys(CAPS)) { p[cat] = p[cat] || {}; Object.assign(p[cat], st[cat]); }
  p.level = st.level; p.legacyUnlocked = true;
  p.inventory = []; p.equipped = {}; p.socketed = {};
  if (s > 0.02) SLOTS.forEach((slot, i) => {
    const id = 'model-gear-' + i;
    p.inventory.push({ id, slot: slot.startsWith('ring') ? 'ring' : slot, rarity: st.rarity, plus: st.plus });
    p.equipped[slot] = id;
  });
  for (let t = 17; t < tier; t++) p.dominionCrests[t] = s >= 1.5 ? 4 : s >= 1.2 ? 2 : 1;
  return p;
}

// ---- combat checks ------------------------------------------------------------------
const GATE = t => { try { return createWorld().tierAdvanceWave(t); } catch (e) { return null; } };
function clears(tier, wave, s, seed = 117) {
  const h = createWorld(seed); applyStage(h, s, tier);
  const run = h.run();
  run.phase = 'ready'; run.wave = wave; run.tier = tier; run.speed = 1;
  run.maxHealth = h.maxWall(); run.health = run.maxHealth; h.beginWave();
  for (let k = 0; k < 60 * 20 && run.phase === 'fighting'; k++) h.tick(.05);
  return run.phase === 'intermission' || run.phase === 'completed';
}
// A short marathon: waves (wave-window+1 .. wave) back to back, so wall damage accumulates as in a
// real siege. A single wave from a full wall is not a fair test: a big enough wall outlasts one wave
// even when nothing dies.
function survives(tier, wave, s, window = 25, seed = 117) {
  const h = createWorld(seed); applyStage(h, s, tier);
  const run = h.run(), start = Math.max(1, wave - window + 1);
  run.phase = 'ready'; run.wave = start; run.tier = tier; run.speed = 1;
  run.maxHealth = h.maxWall(); run.health = run.maxHealth; h.beginWave();
  const cap = (wave - start + 1) * 60 * 20;
  for (let k = 0; k < cap; k++) {
    h.tick(.05);
    if (run.phase === 'fallen' || run.phase === 'ready') return false;
    if ((h.p().bestByTier?.[tier] || 0) >= wave) return true;
  }
  return false;
}
function requiredStage(tier, wave, lo = 0, hi = 2.2, steps = 9, test = survives) {
  if (!test(tier, wave, hi)) return Infinity;
  if (test(tier, wave, lo)) return lo;
  for (let i = 0; i < steps; i++) { const m = (lo + hi) / 2; if (test(tier, wave, m)) hi = m; else lo = m; }
  return +hi.toFixed(3);
}

// ---- economy ------------------------------------------------------------------------
const CUR = ['gold', 'essence', 'knowledge', 'sigils'];
const BUY = { training: 'train:', stations: 'station:', research: 'research:', legacy: 'legacy:', ascension: 'ascension:', sovereignOaths: 'oath:' };
function stageCost(s0, s1) {
  const h = createWorld(), p = applyStage(h, s0, 30), target = stageAt(s1), tot = Object.fromEntries(CUR.map(c => [c, 0])), blocked = new Set();
  p.level = target.level; p.milestones = p.milestones || {};
  for (let t = 1; t <= 30; t++) for (const w of h.tierMilestones(t)) p.milestones[t + ':' + w] = true;
  const BIG = 1e14;
  for (const [cat, prefix] of Object.entries(BUY)) for (const id of Object.keys(target[cat])) {
    for (let g = 0; (p[cat][id] || 0) < target[cat][id] && g < 3000; g++) {
      for (const c of CUR) p[c] = BIG;
      const r0 = p[cat][id] || 0; h.action(prefix + id);
      if ((p[cat][id] || 0) === r0) { blocked.add(cat + ':' + id); break; }
      for (const c of CUR) tot[c] += BIG - p[c];
    }
  }
  for (const g of p.inventory) for (let k = 0; g.plus < target.plus && k < 100; k++) {
    for (const c of CUR) p[c] = BIG; const r0 = g.plus; h.action('enhance:' + g.id);
    if (g.plus === r0) { blocked.add('enhance'); break; } for (const c of CUR) tot[c] += BIG - p[c];
  }
  return { cost: tot, blocked: [...blocked] };
}
function siege(tier, start, s, capMin = 20) {
  const h = createWorld(), p = applyStage(h, s, tier), run = h.run();
  const before = Object.fromEntries(CUR.map(c => [c, Number(p[c]) || 0]));
  run.phase = 'ready'; run.wave = start; run.tier = tier; run.speed = 1;
  run.maxHealth = h.maxWall(); run.health = run.maxHealth; h.beginWave();
  let k = 0; const cap = capMin * 60 * 20;
  while (run.phase !== 'fallen' && run.phase !== 'ready' && k < cap) { h.tick(.05); k++; }
  const last = run.wave, fell = run.phase === 'fallen';
  if (!fell && run.phase !== 'ready') try { h.retreatFromSiege(); } catch (e) {}
  const sec = k * .05 + 60; // plus a minute between sieges, so instant defeats don't look profitable
  return { tier, start, last, fell, min: +(sec / 60).toFixed(1), perHour: Object.fromEntries(CUR.map(c => [c, ((Number(p[c]) || 0) - before[c]) / sec * 3600])) };
}
function frontier(tier, s) {
  if (!clears(tier, 1, s)) return 0;
  let lo = 1, hi = 10000;
  if (clears(tier, hi, s)) return hi;
  while (hi - lo > Math.max(5, lo * .03)) { const m = Math.round(Math.sqrt(lo * hi)); if (clears(tier, m, s)) lo = m; else hi = m; }
  return lo;
}

module.exports = { KNOBS, createWorld, applyStage, stageAt, clears, survives, requiredStage, stageCost, siege, frontier, GATE, CAPS, CUR };

if (require.main === module) {
  const mode = process.argv[2] || 'gates';
  const tiers = (process.env.TIERS || Array.from({ length: 30 }, (_, i) => i + 1).join(',')).split(',').map(Number);
  if (mode === 'gates' || mode === 'deep') {
    const out = {};
    for (const t of tiers) {
      const wave = mode === 'gates' ? GATE(t) : 10000;
      if (!wave) continue;
      out[t] = requiredStage(t, wave);
      console.log(JSON.stringify({ tier: t, wave, stage: out[t] }));
    }
    console.log(mode.toUpperCase(), JSON.stringify(out));
  } else if (mode === 'economy') {
    const gates = JSON.parse(process.env.GATES || '{}'); // tier -> stage needed for its gate (from `gates`)
    const ss = (process.argv[3] || '0.05,0.1,0.2,0.3,0.45,0.6,0.8,1,1.2,1.4,1.6,1.8,2').split(',').map(Number);
    let hours = 0;
    for (let i = 0; i < ss.length; i++) {
      const s = ss[i];
      let U = 1; while (U < 30 && gates[U] !== undefined && gates[U] <= s) U++;
      const next = ss[i + 1], c = next !== undefined ? stageCost(s, next) : null;
      // Farm where the next upgrades are funded fastest: the top tier or a few below it, from the
      // deepest checkpoint, one checkpoint back, or wave 1.
      const spots = [];
      for (const t of [...new Set([U, U - 1, U - 3, U - 6].filter(x => x >= 1))]) {
        const W = frontier(t, s), cp = Math.max(1, Math.floor(W / 500) * 500);
        for (const start of [...new Set([cp, Math.max(1, cp - 500), 1])]) spots.push({ t, start, W });
      }
      let best = null;
      for (const sp of spots) {
        const sg = siege(sp.t, sp.start, s, Number(process.env.CAP || 12));
        const hrs = c ? Math.max(...['gold', 'essence', 'knowledge'].map(k => c.cost[k] > 0 ? c.cost[k] / Math.max(1, sg.perHour[k]) : 0)) : -sg.perHour.essence;
        if (!best || hrs < best.hrs) best = { hrs, sg, W: sp.W };
      }
      const sg = best.sg, W = best.W, seg = c ? best.hrs : 0;
      const row = { s, tier: U, frontier: W, siege: sg, nextCost: c && c.cost, blocked: c && c.blocked, segHours: +seg.toFixed(1), hoursAtS: +hours.toFixed(1) };
      hours += seg;
      console.log(JSON.stringify(row));
    }
    console.log('TOTAL sim hours fresh->max', hours.toFixed(0));
  }
}
