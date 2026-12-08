/* Primal Knight sound: effects and music synthesized with Web Audio.
 *
 * No audio files: every effect and the music are built from oscillators,
 * filtered noise and envelopes, so nothing extra downloads and it all works
 * offline. game.js calls window.PKAudio.sfx(name) and .music(mode); both are
 * no-ops until the first tap (browsers, iOS especially, only start audio
 * from a user gesture) and can never throw into the game.
 *
 *   sfx names:  shot ballista lightning hit crit kill bossDown wallHit bossHorn
 *               waveStart waveClear levelUp milestone unlock defeat volley arcane
 *               aegis ui purchase
 *   music:      'calm' (menus), 'battle', 'boss', 'off'
 *
 * Settings live in localStorage 'primal_knight_audio_v1' on this device only.
 */
(function () {
  'use strict';
  var KEY = 'primal_knight_audio_v1';
  var settings = { sfx: 0.8, music: 0.45, muted: false };
  try {
    var saved = JSON.parse(localStorage.getItem(KEY) || 'null');
    if (saved && typeof saved === 'object') {
      if (isFinite(saved.sfx)) settings.sfx = clamp(+saved.sfx, 0, 1);
      if (isFinite(saved.music)) settings.music = clamp(+saved.music, 0, 1);
      settings.muted = !!saved.muted;
    }
  } catch (e) { /* storage unavailable: defaults for this session */ }

  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function persist() { try { localStorage.setItem(KEY, JSON.stringify(settings)); } catch (e) {} }

  var ctx = null, master, sfxBus, musicBus, reverbIn, musicRevIn, noiseBuf, unlocked = false;
  var voices = 0, MAX_VOICES = 28, last = {};

  function build() {
    if (ctx) return ctx;
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    try { ctx = new AC({ latencyHint: 'interactive' }); } catch (e) { ctx = new AC(); }
    var comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -14; comp.knee.value = 10; comp.ratio.value = 4;
    comp.attack.value = 0.004; comp.release.value = 0.18;
    master = ctx.createGain();
    master.connect(comp); comp.connect(ctx.destination);
    sfxBus = ctx.createGain(); sfxBus.connect(master);
    musicBus = ctx.createGain(); musicBus.connect(master);
    // a small stone-hall reverb from a generated impulse; one per bus so the
    // effects and music volume controls also govern their reverb tails
    var len = Math.floor(ctx.sampleRate * 1.9);
    var ir = ctx.createBuffer(2, len, ctx.sampleRate);
    for (var ch = 0; ch < 2; ch++) {
      var d = ir.getChannelData(ch);
      for (var i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3.2);
    }
    function hall(into, level) {
      var c = ctx.createConvolver(); c.buffer = ir;
      var g = ctx.createGain(); g.gain.value = level;
      g.connect(c); c.connect(into);
      return g;
    }
    reverbIn = hall(sfxBus, 0.22);
    musicRevIn = hall(musicBus, 0.3);
    noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    var nd = noiseBuf.getChannelData(0);
    for (var j = 0; j < nd.length; j++) nd[j] = Math.random() * 2 - 1;
    applyVolumes();
    return ctx;
  }

  function applyVolumes() {
    if (!ctx) return;
    var t = ctx.currentTime;
    master.gain.setTargetAtTime(settings.muted ? 0 : 0.9, t, 0.05);
    sfxBus.gain.setTargetAtTime(settings.sfx * 0.9, t, 0.05);
    musicBus.gain.setTargetAtTime(settings.music * 0.55, t, 0.2);
  }

  function unlock() {
    if (!build()) return;
    try {
      // iOS 17+: mix with other audio and respect the silent switch, like a game should
      if (navigator.audioSession) navigator.audioSession.type = 'ambient';
    } catch (e) {}
    if (ctx.state !== 'running') ctx.resume().catch(function () {});
    if (!unlocked) {
      // a silent buffer started inside the gesture fully wakes older iOS Safari
      var b = ctx.createBufferSource(); b.buffer = ctx.createBuffer(1, 1, 22050); b.connect(ctx.destination); b.start(0);
      unlocked = true;
      Music.start();
    }
  }
  ['pointerdown', 'touchend', 'keydown', 'click'].forEach(function (ev) {
    window.addEventListener(ev, unlock, { capture: true, passive: true });
  });
  document.addEventListener('visibilitychange', function () {
    if (!ctx) return;
    if (document.hidden) ctx.suspend().catch(function () {});
    else if (unlocked) ctx.resume().catch(function () {});
  });

  // ------------------------------------------------------------------ voices
  function ready() { return ctx && unlocked && ctx.state === 'running' && !settings.muted; }

  function env(g, t, a, peak, dec, sus) {
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(Math.max(0.0002, peak), t + Math.max(0.002, a));
    g.gain.exponentialRampToValueAtTime(Math.max(0.0001, sus || 0.0001), t + a + dec);
  }

  function out(node, o) {
    var dest = o.bus || sfxBus;
    var tail = node;
    if (o.pan && ctx.createStereoPanner) {
      var p = ctx.createStereoPanner(); p.pan.value = clamp(o.pan, -1, 1); node.connect(p); tail = p;
    }
    tail.connect(dest);
    // effects choose their own reverb amount; music layers send as a whole (see layer())
    if (o.wet && dest === sfxBus) { var w = ctx.createGain(); w.gain.value = o.wet; tail.connect(w); w.connect(reverbIn); }
  }

  function tone(freq, dur, o) {
    o = o || {};
    var t = o.when || ctx.currentTime;
    var osc = ctx.createOscillator(), g = ctx.createGain();
    osc.type = o.type || 'sine';
    osc.frequency.setValueAtTime(freq, t);
    if (o.slide) osc.frequency.exponentialRampToValueAtTime(Math.max(20, o.slide), t + (o.slideTime || dur));
    if (o.detune) osc.detune.value = o.detune;
    var node = osc;
    if (o.lp) {
      var f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(o.lp, t); f.Q.value = o.q || 0.7;
      if (o.lpTo) f.frequency.exponentialRampToValueAtTime(o.lpTo, t + dur);
      osc.connect(f); node = f;
    }
    node.connect(g);
    env(g, t, o.attack || 0.005, o.gain || 0.1, dur, o.sustain);
    out(g, o);
    osc.start(t); osc.stop(t + (o.attack || 0.005) + dur + 0.05);
    voices++; osc.onended = function () { voices--; };
    return osc;
  }

  function noise(dur, o) {
    o = o || {};
    var t = o.when || ctx.currentTime;
    var src = ctx.createBufferSource(); src.buffer = noiseBuf;
    src.playbackRate.value = o.rate || 1;
    var f = ctx.createBiquadFilter(); f.type = o.filter || 'bandpass';
    f.frequency.setValueAtTime(o.freq || 1000, t); f.Q.value = o.q || 1;
    if (o.sweep) f.frequency.exponentialRampToValueAtTime(o.sweep, t + dur);
    var g = ctx.createGain();
    src.connect(f); f.connect(g);
    env(g, t, o.attack || 0.003, o.gain || 0.1, dur);
    out(g, o);
    var off = Math.random() * 1.5;
    src.start(t, off, dur + 0.1);
    voices++; src.onended = function () { voices--; };
  }

  function vary(v, amt) { return v * (1 + (Math.random() * 2 - 1) * amt); }
  function hz(note) { return 440 * Math.pow(2, (note - 69) / 12); }

  // ------------------------------------------------------------------ effects
  // [min seconds between plays, priority (0 low .. 2 essential), play fn]
  var FX = {
    shot: [0.08, 0, function (o) {
      noise(0.11, { freq: vary(2600, 0.1), sweep: 700, q: 1.4, gain: 0.07, pan: o.pan });
      tone(vary(190, 0.08), 0.07, { type: 'triangle', slide: 95, gain: 0.05, pan: o.pan });
    }],
    ballista: [0.12, 1, function (o) {
      tone(110, 0.16, { type: 'square', slide: 48, lp: 700, gain: 0.09, pan: -0.5 });
      noise(0.22, { freq: 1200, sweep: 260, q: 1.1, gain: 0.13, pan: -0.5 });
      noise(0.05, { filter: 'highpass', freq: 3500, gain: 0.04, pan: -0.5 });
    }],
    lightning: [0.12, 1, function (o) {
      var t = ctx.currentTime;
      for (var i = 0; i < 4; i++) noise(0.035, { filter: 'highpass', freq: vary(3800, 0.2), gain: 0.06, when: t + i * 0.03, pan: 0.5 });
      tone(vary(1200, 0.1), 0.14, { type: 'sawtooth', slide: 300, lp: 3000, gain: 0.03, pan: 0.5, wet: 0.4 });
    }],
    hit: [0.07, 0, function (o) {
      noise(0.05, { filter: 'lowpass', freq: vary(1400, 0.15), gain: 0.06, pan: o.pan });
      tone(vary(170, 0.1), 0.05, { slide: 85, gain: 0.05, pan: o.pan });
    }],
    crit: [0.12, 1, function (o) {
      noise(0.06, { filter: 'lowpass', freq: 1800, gain: 0.08, pan: o.pan });
      tone(1318, 0.22, { gain: 0.035, pan: o.pan, wet: 0.5 });
      tone(1975, 0.18, { gain: 0.02, pan: o.pan, wet: 0.5 });
    }],
    kill: [0.06, 0, function (o) {
      noise(0.2, { freq: vary(700, 0.15), sweep: 160, q: 0.9, gain: 0.08, pan: o.pan });
      tone(vary(300, 0.1), 0.14, { type: 'triangle', slide: 140, gain: 0.035, pan: o.pan });
    }],
    bossDown: [0.5, 2, function () {
      tone(72, 1.3, { slide: 32, gain: 0.32 });
      noise(1.1, { filter: 'lowpass', freq: 500, sweep: 80, gain: 0.22, wet: 0.5 });
      var t = ctx.currentTime + 0.25;
      [62, 69, 74, 78].forEach(function (n, i) { tone(hz(n), 0.9, { type: 'triangle', when: t + i * 0.09, gain: 0.05, wet: 0.5 }); });
    }],
    wallHit: [0.14, 1, function () {
      tone(58, 0.32, { slide: 38, gain: 0.2 });
      noise(0.28, { filter: 'lowpass', freq: 380, gain: 0.16 });
      noise(0.12, { filter: 'highpass', freq: 2400, gain: 0.025, when: ctx.currentTime + 0.04 });
    }],
    bossHorn: [2, 2, function () {
      var t = ctx.currentTime;
      [[50, 0, 0.8], [57, 0.75, 1.3]].forEach(function (n) {
        [-7, 7].forEach(function (det) {
          tone(hz(n[0]), n[2], { type: 'sawtooth', detune: det, lp: 520, lpTo: 900, attack: 0.14, gain: 0.07, when: t + n[1], sustain: 0.03, wet: 0.6 });
        });
      });
      for (var i = 0; i < 3; i++) drum(t + i * 0.36, 0.35);
    }],
    waveStart: [1, 1, function () { var t = ctx.currentTime; drum(t, 0.22); drum(t + 0.18, 0.16); }],
    waveClear: [0.8, 2, function () {
      var t = ctx.currentTime;
      [62, 66, 69, 74].forEach(function (n, i) {
        tone(hz(n), 0.5, { type: 'triangle', when: t + i * 0.11, gain: 0.06, wet: 0.45 });
        tone(hz(n), 0.35, { type: 'square', lp: 1600, when: t + i * 0.11, gain: 0.015 });
      });
      noise(0.5, { filter: 'highpass', freq: 6000, gain: 0.02, when: t + 0.35, wet: 0.6 });
    }],
    levelUp: [0.8, 2, function () {
      var t = ctx.currentTime;
      [69, 73, 76, 81, 85].forEach(function (n, i) { tone(hz(n), 0.45, { type: 'triangle', when: t + i * 0.07, gain: 0.05, wet: 0.55 }); });
      noise(0.6, { filter: 'highpass', freq: 5000, sweep: 9000, gain: 0.025, when: t + 0.2, wet: 0.7 });
    }],
    milestone: [1, 2, function () { bell(74, 0); bell(81, 0.14); bell(86, 0.28); }],
    unlock: [1, 2, function () {
      var t = ctx.currentTime;
      [50, 57, 62].forEach(function (n) { [-6, 6].forEach(function (d) { tone(hz(n), 1.4, { type: 'sawtooth', detune: d, lp: 900, attack: 0.08, gain: 0.04, when: t, sustain: 0.01, wet: 0.6 }); }); });
      [74, 78, 81, 86].forEach(function (n, i) { tone(hz(n), 0.7, { type: 'triangle', when: t + 0.3 + i * 0.12, gain: 0.05, wet: 0.6 }); });
      drum(t, 0.4);
    }],
    defeat: [2, 2, function () {
      var t = ctx.currentTime;
      [[50, 0], [48, 0.5], [46, 1.0]].forEach(function (n) {
        [-8, 8].forEach(function (d) { tone(hz(n[0]), 0.9, { type: 'sawtooth', detune: d, lp: 600, attack: 0.06, gain: 0.05, when: t + n[1], wet: 0.6 }); });
      });
      tone(55, 1.6, { slide: 30, gain: 0.22, when: t });
    }],
    volley: [0.3, 1, function () {
      var t = ctx.currentTime;
      for (var i = 0; i < 3; i++) {
        noise(0.12, { freq: vary(2800, 0.1), sweep: 800, q: 1.4, gain: 0.07, when: t + i * 0.045, pan: (i - 1) * 0.3 });
        tone(vary(210, 0.06), 0.08, { type: 'triangle', slide: 100, gain: 0.04, when: t + i * 0.045 });
      }
    }],
    arcane: [0.3, 1, function () {
      var t = ctx.currentTime;
      [76, 83, 88].forEach(function (n, i) { tone(hz(n), 0.5, { type: 'sine', when: t + i * 0.03, gain: 0.03, slide: hz(n) * 1.06, wet: 0.7 }); });
      noise(0.35, { filter: 'highpass', freq: 2000, sweep: 8000, gain: 0.03, wet: 0.6 });
    }],
    aegis: [0.4, 1, function () {
      var t = ctx.currentTime;
      [62, 69, 74].forEach(function (n) { tone(hz(n), 0.8, { type: 'triangle', attack: 0.09, gain: 0.04, when: t, wet: 0.6 }); });
      tone(hz(38), 0.7, { attack: 0.05, gain: 0.08, when: t });
    }],
    ui: [0.04, 1, function () {
      tone(1500, 0.03, { gain: 0.025 });
      noise(0.015, { filter: 'highpass', freq: 4000, gain: 0.012 });
    }],
    purchase: [0.08, 1, function () {
      var t = ctx.currentTime;
      tone(1568, 0.16, { type: 'triangle', gain: 0.045, when: t, wet: 0.3 });
      tone(2093, 0.22, { type: 'triangle', gain: 0.04, when: t + 0.055, wet: 0.3 });
    }]
  };

  function drum(t, gain) {
    tone(105, 0.28, { slide: 52, gain: gain, when: t, wet: 0.3 });
    noise(0.12, { filter: 'lowpass', freq: 900, gain: gain * 0.35, when: t });
  }

  function bell(note, delay) {
    var t = ctx.currentTime + delay, f = hz(note);
    [[1, 0.05], [2.76, 0.02], [5.4, 0.01]].forEach(function (p) { tone(f * p[0], 1.6 / p[0] + 0.3, { gain: p[1], when: t, wet: 0.7 }); });
  }

  function sfx(name, o) {
    try {
      if (!ready()) return;
      var fx = FX[name]; if (!fx) return;
      var now = ctx.currentTime;
      if (last[name] && now - last[name] < fx[0]) return;
      if (voices > MAX_VOICES && fx[1] < 2) return;
      if (voices > MAX_VOICES * 0.7 && fx[1] < 1) return;
      last[name] = now;
      fx[2](o || {});
    } catch (e) { /* audio must never break the game */ }
  }

  // ------------------------------------------------------------------ music
  // D dorian, i - VII - VI - VII (Dm C Bb C), 8th-note steps. Calm: drone and a sparse
  // plucked melody. Battle adds frame drums and a shaker; boss adds a low ostinato.
  var Music = (function () {
    var mode = 'calm', target = 'calm', timer = null, nextTime = 0, step = 0, rng = 1;
    var layers = {};
    var CHORDS = [[38, 45, 50, 53, 57], [36, 43, 48, 52, 55], [34, 41, 46, 50, 53], [36, 43, 48, 52, 55]];
    var SCALE = [62, 64, 65, 67, 69, 71, 72, 74, 76, 77];
    function rand() { rng = (rng * 16807) % 2147483647; return (rng - 1) / 2147483646; }
    function layer(name) {
      if (!layers[name]) {
        var g = ctx.createGain(); g.gain.value = 0; g.connect(musicBus);
        var send = ctx.createGain(); send.gain.value = name === 'drums' ? 0.25 : 0.8; g.connect(send); send.connect(musicRevIn);
        layers[name] = g;
      }
      return layers[name];
    }
    function levels(m) {
      // gains for each layer per mode
      return {
        drone: m === 'off' ? 0 : m === 'calm' ? 0.55 : 0.4,
        pluck: m === 'off' ? 0 : m === 'boss' ? 0.5 : 0.7,
        drums: m === 'battle' ? 0.55 : m === 'boss' ? 0.8 : 0,
        bass: m === 'boss' ? 0.6 : 0
      };
    }
    function fade() {
      var lv = levels(target), t = ctx.currentTime;
      for (var k in lv) layer(k).gain.setTargetAtTime(lv[k], t, 1.2);
      mode = target;
    }
    function pad(notes, t, dur) {
      notes.slice(0, 2).forEach(function (n) {
        [-9, 9].forEach(function (d) {
          tone(hz(n), dur, { type: 'sawtooth', detune: d, lp: 420, attack: 0.9, gain: 0.05, sustain: 0.03, when: t, bus: layer('drone'), wet: 0.5 });
        });
      });
    }
    function pluck(note, t, vel) {
      tone(hz(note), 0.55, { type: 'triangle', lp: 3200, lpTo: 500, gain: 0.07 * vel, when: t, bus: layer('pluck'), wet: 0.5 });
      tone(hz(note) * 2, 0.18, { type: 'sine', gain: 0.012 * vel, when: t, bus: layer('pluck') });
    }
    function frame(t, accent) {
      tone(accent ? 92 : 120, 0.3, { slide: 50, gain: accent ? 0.22 : 0.12, when: t, bus: layer('drums') });
      noise(0.09, { filter: 'lowpass', freq: 1100, gain: accent ? 0.06 : 0.035, when: t, bus: layer('drums') });
    }
    function shaker(t, g) { noise(0.04, { filter: 'highpass', freq: 7000, gain: g, when: t, bus: layer('drums') }); }
    function tick() {
      if (!ctx || ctx.state !== 'running') return;
      var bpm = target === 'calm' ? 76 : target === 'boss' ? 112 : 98;
      var eighth = 60 / bpm / 2;
      if (nextTime < ctx.currentTime) nextTime = ctx.currentTime + 0.05;
      while (nextTime < ctx.currentTime + 0.25) {
        var bar = Math.floor(step / 8), pos = step % 8, chord = CHORDS[Math.floor(bar / 2) % 4];
        if (pos === 0 && bar % 2 === 0) pad(chord, nextTime, eighth * 16);
        // melody: chord tones on strong beats, scale steps between, phrases of 2 bars
        var play = pos % 2 === 0 ? rand() < 0.8 : rand() < (target === 'calm' ? 0.18 : 0.42);
        if (play) {
          var n;
          if (pos % 4 === 0) n = chord[2 + Math.floor(rand() * 3)] + 12;
          else n = SCALE[Math.floor(rand() * SCALE.length)];
          if (bar % 8 === 7 && pos >= 4) n = 62; // resolve home at the end of each 8-bar phrase
          pluck(n, nextTime, pos % 4 === 0 ? 1 : 0.7);
        }
        if (target !== 'calm') {
          if (pos === 0 || pos === 3 || pos === 6) frame(nextTime, pos === 0);
          if (target === 'boss' && pos === 4) frame(nextTime, true);
          shaker(nextTime, pos % 2 ? 0.012 : 0.02);
        }
        if (target === 'boss' && pos % 2 === 0) {
          tone(hz(chord[0]), eighth * 0.9, { type: 'sawtooth', lp: 380, gain: 0.09, when: nextTime, bus: layer('bass') });
        }
        nextTime += eighth; step++;
      }
    }
    return {
      start: function () {
        if (timer || !ctx) return;
        rng = 1 + Math.floor(Math.random() * 1e6);
        fade();
        timer = setInterval(function () { try { tick(); } catch (e) {} }, 80);
      },
      set: function (m) {
        if (['calm', 'battle', 'boss', 'off'].indexOf(m) < 0) return;
        if (m === target) return;
        target = m;
        if (ctx) fade();
      },
      mode: function () { return target; }
    };
  })();

  // Level-ups and milestones arrive as platform events from game.js.
  window.addEventListener('pk:levelUp', function () { sfx('levelUp'); });
  window.addEventListener('pk:milestone', function () { sfx('milestone'); });
  // A soft tick for every button press anywhere in the interface.
  document.addEventListener('click', function (e) {
    var b = e.target && e.target.closest && e.target.closest('button');
    if (b && !b.disabled) sfx('ui');
  }, true);

  window.PKAudio = {
    sfx: sfx,
    music: function (m) { try { Music.set(m); } catch (e) {} },
    settings: function () { return { sfx: settings.sfx, music: settings.music, muted: settings.muted }; },
    set: function (key, value) {
      if (key === 'muted') settings.muted = !!value;
      else if (key === 'sfx' || key === 'music') settings[key] = clamp(+value || 0, 0, 1);
      else return;
      persist(); applyVolumes();
    },
    state: function () { return ctx ? ctx.state : 'none'; }
  };
})();
