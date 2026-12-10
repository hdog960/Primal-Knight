'use strict';
// Royal Treasury (Dec 2026): Milestone Pass, Starter Pack, Royal Charter and optional ad bonuses,
// on the real engine with a stand-in App Store and ad provider (the native app supplies the real ones).
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const code = fs.readFileSync('game.js', 'utf8');
const SAVE = 'primal_knight_onslaught_save_v1';

function world(store = new Map(), platform = null) {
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
    window: { __PK_TEST__: true, addEventListener() {}, PKPlatform: platform ? { event() {}, ...platform } : undefined },
    localStorage: { getItem: k => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: k => store.delete(k), key: i => [...store.keys()][i], get length() { return store.size; } },
    navigator: {}, Math, Date, setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, requestAnimationFrame() {},
    performance: { now: () => 1000 }, console: { log() {}, warn() {}, error() {} }, confirm: m => { confirms.push(m); return true; },
    Blob, Response, TextEncoder, TextDecoder, CompressionStream, DecompressionStream, btoa, atob, Uint8Array, Promise,
    URL: { createObjectURL() { return 'blob:x'; }, revokeObjectURL() {} }
  };
  vm.runInNewContext(code, sandbox, { filename: 'game.js' });
  return { h: sandbox.window.__PK_TEST_TOOLS__, store, confirms, el };
}

const fakeStore = () => {
  const s = { owned: new Set(), next: 'ok', bought: [],
    products: async () => ({ 'pk.pass.1': '$4.99' }),
    purchase: async id => { if (s.next === 'cancel') return false; if (s.next === 'error') throw new Error('network'); s.owned.add(id); s.bought.push(id); return true; },
    restore: async () => [...s.owned] };
  return s;
};
const fakeAds = () => { const a = { shown: [], answer: true, show: async placement => { a.shown.push(placement); return a.answer; } }; return a; };

(async () => {
  // ---- website: free lane only, nothing to buy, no ads ---------------------------------------
  const web = world();
  const T = web.h.treasury, p = web.h.p();
  assert.equal(T.bands.length, 3);
  for (const band of T.bands) assert.equal(T.passSteps(band).length, 20, 'Ten tiers, two steps each');
  assert.deepEqual([...Object.values(T.products).map(x => x.price)], ['$4.99', '$4.99', '$4.99', '$4.99', '$4.99', '$4.99'], 'Every offer is $4.99');
  const steps1 = T.passSteps(T.bands[0]);
  assert.deepEqual([...steps1.slice(0, 4).map(s => s.wave)], [50, 100, 75, 150], 'Halfway and gate wave of each tier');
  assert.deepEqual([...T.passSteps(T.bands[2]).slice(-2).map(s => s.wave)], [250, 500]);
  const first = steps1[0], last = T.passSteps(T.bands[2]).slice(-1)[0];
  for (const step of [first, last]) {
    const free = T.passReward(step, 'free'), paid = T.passReward(step, 'paid');
    assert(paid.gold >= free.gold * 2.9 && paid.essence >= free.essence * 2.9, 'Pass lane is about three times the free lane');
  }
  assert(T.passReward(last, 'free').gold > T.passReward(first, 'free').gold * 20, 'Rewards grow with tier and depth');
  assert.equal(T.passReward(T.passSteps(T.bands[0])[9], 'paid').gear > 0, true, 'Tier V gate pass reward includes gear');

  assert.equal(T.boostIncome('gold', 1234), 1234, 'No Charter, no banner: income untouched (balance unchanged)');
  assert.equal(T.passReadyCount(), 0);
  p.bestByTier = { 1: 60 };
  assert.equal(T.passReadyCount(), 1, 'Halfway wave of Tier I reached: one free reward ready');
  const goldBefore = p.gold;
  assert.equal(T.claimPassStep('1:half', 'free'), true);
  assert.equal(p.gold, goldBefore + T.passReward(first, 'free').gold);
  assert.equal(T.claimPassStep('1:half', 'free'), false, 'Each reward pays once');
  assert.equal(T.claimPassStep('1:half', 'paid'), false, 'Pass lane locked without the pass');
  assert.equal(T.claimPassStep('1:gate', 'free'), false, 'Unreached steps stay locked');
  const html = T.renderTreasury();
  assert(/APP STORE VERSION/.test(html) && !/WATCH AD/.test(html), 'Website: prices shown, nothing purchasable, no ads');
  assert(/MILESTONE PASS/.test(html) && /TIERS I–X/.test(html));
  assert.equal(await T.buyProduct('pass1'), 'unavailable');
  assert.equal(await T.claimBonus('banner'), false, 'No ads on the website');

  // ---- native app: buying --------------------------------------------------------------------
  const store = fakeStore(), ads = fakeAds();
  const app = world(new Map(), { store, ads });
  const A = app.h.treasury, ap = app.h.p();
  ap.bestByTier = { 1: 150, 2: 80 };
  store.next = 'cancel';
  assert.equal(await A.buyProduct('pass1'), 'cancelled');
  assert.equal(A.passClaimable(A.passSteps(A.bands[0])[0], 'paid'), false, 'A cancelled purchase grants nothing');
  store.next = 'error';
  assert.equal(await A.buyProduct('pass1'), 'error', 'A failed purchase grants nothing');
  store.next = 'ok';
  assert.equal(await A.buyProduct('pass1'), 'bought');
  assert.equal(await A.buyProduct('pass1'), 'unavailable', 'A pass is bought once');
  assert.equal(A.passReadyCount(), 6, 'Tier I both steps + Tier II halfway, in both lanes');
  assert.equal(A.claimAllPass(), 6);
  assert.equal(A.passReadyCount(), 0);
  assert.equal(A.passClaimable(A.passSteps(A.bands[1])[0], 'paid'), false, 'Pass I does not open Pass II');

  const before = { gold: ap.gold, essence: ap.essence, points: ap.points, sigils: ap.sigils, gear: ap.inventory.length + ap.pendingGear.length };
  assert.equal(await A.buyProduct('starter'), 'bought');
  assert.equal(ap.gold - before.gold, 5000);
  assert.equal(ap.essence - before.essence, 1500);
  assert.equal(ap.points - before.points, 3);
  assert.equal(ap.sigils - before.sigils, 10);
  assert.equal(ap.inventory.length + ap.pendingGear.length, before.gear + 1, 'Starter Pack includes a piece of gear');
  assert.equal(ap.treasury.banner, 7200, 'Starter Pack includes 2 hours of War Banner');
  assert.equal(await A.restorePurchases(), 0, 'Restoring on the same save grants nothing twice');
  assert.equal(ap.gold - before.gold, 5000);

  // ---- Royal Charter --------------------------------------------------------------------------
  ap.treasury.banner = 0;
  assert.equal(await A.buyProduct('charter'), 'bought');
  assert.equal(A.boostIncome('gold', 1000), 1100, 'Charter: +10% Gold');
  assert.equal(A.boostIncome('essence', 1000), 1100, 'Charter: +10% Essence');
  assert.equal(A.boostIncome('knowledge', 1000), 1000, 'Knowledge is not boosted');
  ads.shown.length = 0;
  assert.equal(await A.claimBonus('banner'), true);
  assert.equal(ads.shown.length, 1, 'The Charter alone does not remove ads');
  assert.equal(A.boostIncome('gold', 1000), 1350, 'Charter + War Banner');

  // ---- Herald's Seal: no ads, plus a doubled supply drop and 2 hours of banner ----------------------
  const dropBefore = A.dailyDrop().gold;
  ap.treasury.banner = 0;
  assert.equal(await A.buyProduct('noads'), 'bought');
  assert.equal(ap.treasury.banner, 7200, "Herald's Seal: 2 hours of War Banner right away");
  assert(Math.abs(A.dailyDrop().gold - dropBefore * 2) <= dropBefore * 0.02, "Herald's Seal: daily supply drop doubled");
  ads.shown.length = 0;
  assert.equal(await A.claimBonus('drop'), true);
  assert.equal(ads.shown.length, 0, "Herald's Seal: bonuses claimed instantly, no ad");
  assert(/CLAIM/.test(A.renderTreasury()) && !/WATCH AD/.test(A.renderTreasury()));

  // ---- restore on a new device ------------------------------------------------------------------
  const phone2 = world(new Map(), { store, ads: fakeAds() });
  const B = phone2.h.treasury, bp = phone2.h.p();
  const gold0 = bp.gold;
  assert.equal(await B.restorePurchases(), 4, "Pass I, Starter Pack, Charter and Herald's Seal restored");
  assert.equal(bp.purchases.charter && bp.purchases.noads && bp.purchases.pass1 && bp.purchases.starter, true);
  assert.equal(bp.gold - gold0, 5000, 'A fresh save gets its Starter Pack contents');

  // ---- optional ads (no Charter) ---------------------------------------------------------------
  const ads3 = fakeAds();
  const free = world(new Map(), { store: fakeStore(), ads: ads3 });
  const F = free.h.treasury, fp = free.h.p();
  assert(/WATCH AD/.test(F.renderTreasury()), 'Bonus buttons say they play an ad');
  ads3.answer = false;
  assert.equal(await F.claimBonus('banner'), false, 'Ad skipped or failed: no reward, no penalty');
  assert.equal(fp.treasury.banner, 0);
  ads3.answer = true;
  assert.equal(await F.claimBonus('banner'), true);
  assert.equal(fp.treasury.banner, 1800, '+30 minutes of War Banner');
  assert.deepEqual([...ads3.shown], ['banner', 'banner']);
  assert.equal(await F.claimBonus('banner'), true);
  assert.equal(fp.treasury.banner, 3600);
  assert.equal(await F.claimBonus('banner'), false, 'Two War Banner ads a day');
  fp.treasury.banner = 7000; fp.treasury.bannersToday = 0;
  assert.equal(await F.claimBonus('banner'), false, 'Bank holds up to 2 hours');
  F.tickTreasury(400);
  assert.equal(fp.treasury.banner, 6600, 'The banner burns only while fighting');
  assert.equal(F.boostIncome('gold', 1000), 1250, 'War Banner: +25% Gold');

  F.setRun({ phase: 'fighting', spoils: null, spoilTime: 0 });
  assert.equal(await F.claimBonus('drop'), false, 'Never offered mid-siege');
  fp.treasury.banner = 0;
  F.tickTreasury(400);
  F.boostIncome('gold', 800); F.boostIncome('essence', 400); F.boostIncome('knowledge', 100);
  F.captureSiegeSpoils();
  F.setRun({ phase: 'ready' });
  const offer = F.spoilsOffer();
  assert.deepEqual(JSON.parse(JSON.stringify(offer)), { gold: 400, essence: 200, knowledge: 50 }, '+50% of what a short siege earned');
  const g = fp.gold;
  assert.equal(await F.claimBonus('spoils'), true);
  assert.equal(fp.gold - g, 400);
  assert.equal(F.spoilsOffer(), null, 'Once per siege');
  F.setLastSpoils({ gold: 7200, essence: 0, knowledge: 0, seconds: 3600, claimed: false });
  assert.equal(F.spoilsOffer().gold, 600, 'A one-hour siege: capped at five minutes of its income');
  for (let i = 0; i < 2; i++) { F.setLastSpoils({ gold: 10, essence: 0, knowledge: 0, seconds: 60, claimed: false }); assert.equal(await F.claimBonus('spoils'), true); }
  F.setLastSpoils({ gold: 10, essence: 0, knowledge: 0, seconds: 60, claimed: false });
  assert.equal(F.spoilsOffer(), null, 'Three spoils bonuses a day');

  assert.equal(await F.claimBonus('drop'), true);
  assert.equal(await F.claimBonus('drop'), false, 'One supply drop a day');
  assert.equal(F.dailyDrop().gold > 0, true);
  F.renderTreasuryBar();

  // ---- saves ---------------------------------------------------------------------------------
  app.h.save();
  const reloaded = world(app.store, { store, ads: fakeAds() });
  const R = reloaded.h.p();
  assert.equal(R.purchases.charter, true, 'Purchases survive a reload');
  assert.equal(R.passClaims['1:gate:paid'], 1, 'Claims survive a reload');
  const broken = JSON.parse(app.store.get(SAVE));
  broken.treasury = { banner: 'lots', spoilsToday: -4 }; broken.passClaims = [1, 2];
  app.store.set(SAVE, JSON.stringify(broken));
  const fixed = world(app.store).h.p();
  assert.equal(fixed.treasury.banner, 0, 'Damaged treasury fields are repaired, not fatal');
  assert.equal(fixed.treasury.spoilsToday, 0);
  assert.deepEqual(JSON.parse(JSON.stringify(fixed.passClaims)), {});

  console.log('PASS: Royal Treasury');
})().catch(e => { console.error(e); process.exit(1); });
