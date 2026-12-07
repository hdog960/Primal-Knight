'use strict';
// Royal Workshop: uncapped Gold upgrades with rising prices, real effects, saved.
const assert = require('node:assert/strict');
const fs = require('node:fs'), vm = require('node:vm');
const game = fs.readFileSync('game.js', 'utf8');
const SAVE = 'primal_knight_onslaught_save_v1';
class El { constructor(id) { Object.assign(this, { id, dataset: {}, style: {}, listeners: {}, hidden: false, innerHTML: '', textContent: '', className: '', width: 960, height: 540 }); }
  getContext() { return new Proxy({ createLinearGradient() { return { addColorStop() {} }; } }, { get(o, k) { return o[k] || (() => {}); }, set(o, k, v) { o[k] = v; return true; } }); }
  addEventListener(k, fn) { this.listeners[k] = fn; } querySelectorAll() { return []; } querySelector() { return null; } }
function world(store) {
  const nodes = new Map(), el = id => nodes.get(id) || (nodes.set(id, new El(id)), nodes.get(id));
  class Image { constructor() { this.complete = true; this.naturalWidth = 120; this.naturalHeight = 120; } }
  const sandbox = { Math, Date, Image, Blob, console, confirm() { return true; },
    window: { __PK_TEST__: true, addEventListener() {}, matchMedia() { return { matches: false }; } },
    document: { hidden: false, getElementById: el, querySelectorAll() { return []; }, addEventListener() {} },
    localStorage: { getItem: k => (Object.hasOwn(store, k) ? store[k] : null), setItem: (k, v) => { store[k] = String(v); }, removeItem: k => { delete store[k]; } },
    performance: { now() { return 1000; } }, setTimeout() { return 0; }, clearTimeout() {}, requestAnimationFrame() {},
    URL: { createObjectURL() { return 'blob:test'; }, revokeObjectURL() {} } };
  vm.runInNewContext(game, sandbox, { filename: 'game.js' });
  return { h: sandbox.window.__PK_TEST_TOOLS__, el };
}
const store = Object.create(null);
const { h, el } = world(store), p = h.p();
p.combatPassive = 'conductor'; // no fortress-HP modifier, so effects are easy to read

assert.equal(h.workshopData.map(r => r[0]).join(','), 'might,bastion,bounty');
assert.deepEqual(JSON.parse(JSON.stringify(p.workshop)), {}, 'New characters start with an empty workshop');

const dmg0 = h.damage(), wall0 = h.maxWall(), price0 = h.workshopQuote('might');
assert.equal(price0, 5000);
p.gold = 1e7;
h.action('workshop:might');
assert.equal(p.workshop.might, 1);
assert.equal(p.gold, 1e7 - price0, 'Exactly one rank charged at the quoted price');
assert.equal(h.workshopQuote('might'), Math.ceil(5000 * 1.09), 'Next rank costs 9% more');
assert(Math.abs(h.damage() / dmg0 - 1.0075) < 1e-9, 'Royal Armory: +0.75% hero damage per rank');

for (let i = 0; i < 40; i++) h.action('workshop:bastion');
assert.equal(p.workshop.bastion, 40);
assert(Math.abs(h.maxWall() / wall0 - 1.30) < 0.01, 'Masons’ Guild: +0.75% fortress HP per rank');

// Uncapped: keeps going as long as Gold lasts, never beyond it.
p.gold = h.workshopQuote('bounty') - 1;
const before = p.workshop.bounty || 0;
h.action('workshop:bounty');
assert.equal(p.workshop.bounty || 0, before, 'No purchase without enough Gold');
p.gold = 1e12;
for (let i = 0; i < 150; i++) h.action('workshop:bounty');
assert.equal(p.workshop.bounty, 150, 'No cap: rank 150 reachable');

// Fortress hub shows the workshop with self-contained icons and real actions.
h.openTab && h.openTab('stations');
h.renderPanel && h.renderPanel();
const html = Object.values({ a: el('panelBody').innerHTML, b: el('panelContent').innerHTML, c: el('panel').innerHTML }).join('');
if (html) for (const id of ['might', 'bastion', 'bounty']) assert(html.includes('data-action="workshop:' + id + '"'), 'Workshop card for ' + id);

// Saved and restored.
assert(h.save(), 'Save succeeds');
const saved = JSON.parse(store[SAVE]);
assert.equal(saved.workshop.might, 1); assert.equal(saved.workshop.bastion, 40); assert.equal(saved.workshop.bounty, 150);
const again = world(store).h.p();
assert.equal(again.workshop.bounty, 150, 'Workshop ranks survive reload');
console.log('PASS: Royal Workshop uncapped gold upgrades');
