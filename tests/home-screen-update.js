'use strict';
// Home Screen auto-update contract: one build id per push, shared by the
// pk-build meta tag and both code asset cache keys, plus a checker that never
// reloads during a siege.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync('index.html', 'utf8');
const game = fs.readFileSync('game.js', 'utf8');

const meta = /<meta name="pk-build" content="(\d+\.\d+\.\d+-b\d{12})">/.exec(html);
assert(meta, 'index.html carries a stamped pk-build meta tag (run tools/stamp-build.py)');
const build = meta[1];
assert.equal((html.match(/<meta name="pk-build"/g) || []).length, 1, 'exactly one pk-build tag');
assert(html.includes('src="game.js?v=' + build + '"'), 'game.js cache key equals the build id');
assert(html.includes('href="style.css?v=' + build + '"'), 'style.css cache key equals the build id');

// The checker must bypass caches and respect an active siege.
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
const checker = scripts.find(s => s.includes('pk-update-ready'));
assert(checker, 'update checker script is present');
assert(/cache:\s*'no-store'/.test(checker), 'update check bypasses the HTTP cache');
assert(/busy\(\)/.test(checker) && /showBanner\(pending\)/.test(checker), 'during a siege the update is offered, not forced');
assert(/recentlyTried/.test(checker), 'reload-loop guard is present');
assert(/window\.__PK_UPDATE_HOOKS__=\{busy:\(\)=>!\['ready','fallen','completed'\]\.includes\(run\.phase\)/.test(game), 'game exposes siege state to the checker');

// Behaviour: simulate the checker with a newer live build.
function simulate({ busy, live, tried }) {
  const replaced = [], appended = [], timers = [], listeners = {};
  const store = new Map(tried ? [['pk-update-tried', tried]] : []);
  const doc = {
    hidden: false,
    querySelector: () => ({ content: build }),
    createElement: () => ({ setAttribute() {}, addEventListener() {} }),
    addEventListener: (n, f) => { listeners[n] = f; },
    body: { appendChild: el => appended.push(el) }
  };
  const ctx = {
    document: doc,
    location: { pathname: '/Primal-Knight/', search: '', hash: '', replace: u => replaced.push(u) },
    history: { replaceState() {} },
    sessionStorage: { getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) },
    window: { __PK_UPDATE_HOOKS__: { busy: () => busy, save: () => true }, addEventListener() {} },
    fetch: () => Promise.resolve({ ok: true, text: () => Promise.resolve('<meta name="pk-build" content="' + live + '">') }),
    setTimeout: f => timers.push(f), setInterval() {}, Date, encodeURIComponent, Number
  };
  ctx.window.fetch = ctx.fetch;
  vm.runInNewContext(checker, ctx);
  timers.forEach(f => f());
  return new Promise(r => setImmediate(() => setImmediate(() => r({ replaced, appended }))));
}

(async () => {
  let r = await simulate({ busy: false, live: build });
  assert.equal(r.replaced.length + r.appended.length, 0, 'same build: nothing happens');
  r = await simulate({ busy: false, live: '9.9.9-b209901010000' });
  assert.equal(r.replaced.length, 1, 'new build between sieges: reload');
  assert(r.replaced[0].includes('?build=9.9.9-b209901010000'), 'reload URL is cache-busted');
  r = await simulate({ busy: true, live: '9.9.9-b209901010000' });
  assert.equal(r.replaced.length, 0, 'never reload during a siege');
  assert.equal(r.appended.length, 1, 'during a siege, show the update button');
  r = await simulate({ busy: false, live: '9.9.9-b209901010000', tried: '9.9.9-b209901010000|' + Date.now() });
  assert.equal(r.replaced.length, 0, 'loop guard: no second automatic reload for the same build');
  assert.equal(r.appended.length, 1, 'loop guard falls back to the button');
  console.log('PASS: Home Screen auto-update build ' + build);
})().catch(e => { console.error(e); process.exit(1); });
