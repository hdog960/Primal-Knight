'use strict';
// Guided tour contract: short, covers the essentials, never runs in the test sandbox, replayable.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const game = fs.readFileSync('game.js', 'utf8');
const css = fs.readFileSync('style.css', 'utf8');
const start = game.indexOf('const tutorialSteps=[');
const steps = game.slice(start, game.indexOf('];', start));
const count = (steps.match(/\{phase:/g) || []).length;
assert(count >= 6 && count <= 9, 'tour stays short: ' + count + ' steps');
for (const topic of ['launchTierButton', "'game'", 'wallText', 'waveName', 'speedButton', "'nav'", 'settingsButton'])
  assert(steps.includes(topic), 'tour covers ' + topic);
for (const word of ['10,000 waves', 'wave 100', 'checkpoint', 'keep every reward', 'HERO', 'POWER', 'GEAR', 'FORTRESS'])
  assert(steps.includes(word), 'tour explains ' + word);
assert(/function startTutorial\(force=false\)\{\n if\(typeof window==='undefined'\|\|window\.__PK_TEST__/.test(game), 'tour never starts inside tests');
assert(game.includes('data-action="replayTutorial"') && game.includes("type==='replayTutorial'"), 'Settings can replay the tour');
assert(game.includes("localStorage.setItem(tutorialKey,'done')"), 'finishing or skipping stores the tour as seen');
assert(css.includes('.coach-hole') && css.includes('body.coach-active #battlePauseStatus{display:none'), 'tour styles present');
console.log('tutorial: ok');
