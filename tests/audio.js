'use strict';
// Sound module contract: safe without Web Audio, settings persist, the page loads it with a build stamp.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const src = fs.readFileSync('audio.js', 'utf8');
const html = fs.readFileSync('index.html', 'utf8');
const game = fs.readFileSync('game.js', 'utf8');

const meta = html.match(/<meta name="pk-build" content="([^"]+)">/)[1];
assert(html.includes('<script src="audio.js?v=' + meta + '"></script>'), 'audio.js carries the same build stamp as game.js');

function load(stored) {
  const store = { primal_knight_audio_v1: stored };
  const listeners = {};
  const win = { addEventListener: (t, f) => { listeners[t] = f; } };
  const sandbox = {
    window: win, navigator: {}, setInterval: () => 1, console,
    document: { hidden: false, addEventListener() {} },
    localStorage: { getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = v; } }
  };
  vm.runInNewContext(src, sandbox);
  return { A: win.PKAudio, store, listeners };
}

// No AudioContext (old browser, test sandbox): every call is a silent no-op.
const { A, store, listeners } = load(null);
assert.equal(JSON.stringify(A.settings()), JSON.stringify({ sfx: 0.8, music: 0.45, muted: false }));
for (const n of ['shot', 'hit', 'kill', 'bossHorn', 'waveClear', 'levelUp', 'nonsense']) A.sfx(n, { pan: 0.4 });
A.music('battle'); A.music('boss'); A.music('bogus');
assert.equal(A.state(), 'none');
assert.doesNotThrow(() => listeners.pointerdown && listeners.pointerdown());

// Settings clamp and persist on this device.
A.set('music', 1.7); A.set('sfx', -1); A.set('muted', 1); A.set('unknown', 5);
assert.deepEqual(JSON.parse(store.primal_knight_audio_v1), { sfx: 0, music: 1, muted: true });
const again = load(store.primal_knight_audio_v1).A;
assert.equal(JSON.stringify(again.settings()), JSON.stringify({ sfx: 0, music: 1, muted: true }));
assert.equal(JSON.stringify(load('not json').A.settings()), JSON.stringify({ sfx: 0.8, music: 0.45, muted: false }), 'corrupt settings fall back to defaults');

// game.js calls sound only through the guarded helper.
assert(/function sfx\(name,o\)\{try\{if\(typeof window!=='undefined'&&window\.PKAudio\)/.test(game));
for (const hook of ["sfx('bossHorn')", "sfx('waveClear')", "sfx('wallHit')", "sfx('defeat')", "sfx('purchase')"])
  assert(game.includes(hook), 'game plays ' + hook);
console.log('audio: ok');
