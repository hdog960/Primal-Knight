'use strict';
// Offline service worker + native platform bridge contract.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync('index.html', 'utf8');
const sw = fs.readFileSync('sw.js', 'utf8');
const platform = fs.readFileSync('platform.js', 'utf8');
const game = fs.readFileSync('game.js', 'utf8');

// Load order: platform bridge before the game; worker registered by the page.
assert(/<script src="platform\.js"><\/script><script src="audio\.js\?v=[^"]+"><\/script><script src="game\.js\?v=/.test(html), 'platform.js and audio.js load right before game.js');
assert(html.includes("navigator.serviceWorker.register('sw.js')"), 'page registers the offline worker');

// The worker must never stand between the updater and the live site.
assert(sw.includes("url.searchParams.has('check')) return;"), 'update checks bypass the worker');
assert(/isPage\) return event\.respondWith\(networkFirst/.test(sw), 'pages are network-first');
assert(/fetch\(request, \{ cache: 'no-store' \}\)/.test(sw), 'page fetches skip the HTTP cache');

// Game hooks.
for (const hook of ["platformEvent('saved',{raw:serialized})", "platformEvent('levelUp',{level:p.level})", "platformEvent('milestone',{tier,wave})"])
  assert(game.includes(hook), 'game emits ' + hook);

// Web behaviour: events only re-broadcast; nothing throws even with odd input.
const seen = [];
const win = { dispatchEvent: e => seen.push(e.type) };
vm.runInNewContext(platform, { window: win, CustomEvent: class { constructor(t, o) { this.type = t; this.detail = o.detail; } } });
assert.equal(win.PKPlatform.native, false, 'web build is not native');
win.PKPlatform.event('saved', { raw: '{}' });
win.PKPlatform.event('milestone', { tier: 1, wave: 100 });
win.PKPlatform.event('levelUp');
assert.deepEqual(seen, ['pk:saved', 'pk:milestone', 'pk:levelUp']);

// Native behaviour: haptics, Game Center id and save mirror are requested.
const calls = [];
const nativeWin = {
  dispatchEvent() {},
  Capacitor: { isNativePlatform: () => true, Plugins: {
    Haptics: { impact: o => calls.push(['haptic', o.style]) },
    GameCenter: { unlockAchievement: o => calls.push(['achievement', o.achievementID]) },
    Preferences: { set: o => calls.push(['mirror', o.key]) }
  } }
};
vm.runInNewContext(platform, { window: nativeWin, CustomEvent: class { constructor(t) { this.type = t; } } });
nativeWin.PKPlatform.event('milestone', { tier: 4, wave: 500 });
nativeWin.PKPlatform.event('saved', { raw: '{"level":2}' });
nativeWin.PKPlatform.event('levelUp', { level: 25 });
assert.deepEqual(calls, [['haptic', 'HEAVY'], ['achievement', 'pk.t4.w500'], ['mirror', 'primal_knight_save_mirror'], ['haptic', 'MEDIUM'], ['achievement', 'pk.level25']]);
console.log('PASS: offline worker + platform bridge');
