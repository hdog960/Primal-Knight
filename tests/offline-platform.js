'use strict';
// Offline service worker + native platform bridge contract.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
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
nativeWin.PKPlatform.event('milestone', { tier: 4, wave: 10000 });
nativeWin.PKPlatform.event('saved', { raw: '{"level":2}' });
nativeWin.PKPlatform.event('levelUp', { level: 25 });
assert.deepEqual(calls, [['haptic', 'HEAVY'], ['achievement', 'pk.t4.w10000'], ['mirror', 'primal_knight_save_mirror'], ['haptic', 'MEDIUM'], ['achievement', 'pk.level25']]);

// Game Center caps a game at 100 achievements: only the curated set is reported.
calls.length = 0;
nativeWin.PKPlatform.event('milestone', { tier: 4, wave: 500 });
nativeWin.PKPlatform.event('levelUp', { level: 75 });
nativeWin.PKPlatform.event('tierUnlocked', { tier: 5 });
assert.deepEqual(calls.filter(c => c[0] === 'achievement'), [['achievement', 'pk.tier5']], 'ordinary milestones and levels are not achievements');
calls.length = 0;
nativeWin.PKPlatform.event('progress', { unlockedTier: 3, level: 230, firstTierBest: 640, deepTiers: [1] });
assert.deepEqual(calls.map(c => c[1]), ['pk.tier2', 'pk.tier3', 'pk.t1.w10', 'pk.t1.w50', 'pk.t1.w10000', 'pk.level25', 'pk.level50', 'pk.level100', 'pk.level200'], 'progress catch-up');
const all = new Set();
const allWin = { dispatchEvent() {}, Capacitor: { isNativePlatform: () => true, Plugins: { GameCenter: { unlockAchievement: o => all.add(o.achievementID) } } } };
vm.runInNewContext(platform, { window: allWin, CustomEvent: class { constructor(t) { this.type = t; } } });
for (let tier = 1; tier <= 30; tier++) {
  allWin.PKPlatform.event('tierUnlocked', { tier });
  for (const wave of [1, 2, 3, 5, 8, 10, 12, 15, 20, 25, 35, 40, 50, 60, 75, 100, 125, 150, 225, 250, 375, 400, 500, 625, 750, 875, 1000, 1250, 1500, 1750, 2000, 2500, 3000, 3500, 4000, 5000, 6000, 6500, 7500, 8000, 8500, 9000, 9500, 10000]) allWin.PKPlatform.event('milestone', { tier, wave });
}
for (let level = 1; level <= 1000; level++) allWin.PKPlatform.event('levelUp', { level });
assert.equal(all.size, 73, 'curated achievement count');
assert(all.size <= 100, 'Game Center limit');
const csv = fs.readFileSync(path.join(__dirname, '..', 'store', 'game-center-achievements.csv'), 'utf8').trim().split('\n').slice(1);
assert.deepEqual(new Set(csv.map(l => l.split(',')[0])), all, 'store CSV lists exactly the reported ids');
assert(csv.reduce((n, l) => n + Number(l.split(',').pop()), 0) <= 1000, 'Game Center points cap');
console.log('PASS: offline worker + platform bridge');
