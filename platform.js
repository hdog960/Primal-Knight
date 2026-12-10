/* Primal Knight platform bridge.
 *
 * The game calls window.PKPlatform.event(name, detail) at a few key moments:
 *   'saved'     { raw }           after every verified save (raw = saved JSON)
 *   'levelUp'   { level }
 *   'milestone' { tier, wave }    a Chronicle milestone was claimed
 *
 * On the web this only re-broadcasts a DOM CustomEvent ('pk:<name>') and does
 * nothing else. Inside a native iPhone wrapper (Capacitor), the same events
 * drive haptics, Game Center achievements and a native save mirror, and
 * window.PKPlatform.cloud gives game.js an iCloud save slot, without touching game.js. Every call is best-effort and can never throw
 * into the game.
 */
(function () {
  'use strict';
  var cap = window.Capacitor;
  var native = !!(cap && typeof cap.isNativePlatform === 'function' && cap.isNativePlatform());
  var plugins = (cap && cap.Plugins) || {};

  function haptic(style) {
    try {
      if (native && plugins.Haptics) plugins.Haptics.impact({ style: style || 'MEDIUM' });
    } catch (e) {}
  }

  // Stable achievement ids for Game Center (create matching ids in App Store Connect).
  function achievementId(name, detail) {
    if (name === 'milestone') return 'pk.t' + detail.tier + '.w' + detail.wave;
    if (name === 'levelUp' && detail.level % 25 === 0) return 'pk.level' + detail.level;
    return null;
  }

  function report(id) {
    try {
      var gc = plugins.GameCenter || plugins.GameConnect;
      if (native && id && gc && gc.unlockAchievement) gc.unlockAchievement({ achievementID: id, percentComplete: 100 });
    } catch (e) {}
  }

  function mirrorSave(raw) {
    try {
      if (native && plugins.Preferences && typeof raw === 'string')
        plugins.Preferences.set({ key: 'primal_knight_save_mirror', value: raw });
    } catch (e) {}
  }

  // iCloud save sync (native app only). game.js stores one verified backup string under one
  // key and decides when to push or pull. The native project provides a CloudSave plugin backed
  // by NSUbiquitousKeyValueStore: get({ key }) -> { value }, set({ key, value }). A save is tens of
  // KB, well inside its 1 MB limit. On the website this stays null and sync is off.
  var cloudPlugin = plugins.CloudSave;
  var cloud = native && cloudPlugin && cloudPlugin.get && cloudPlugin.set ? {
    name: 'iCloud',
    get: function () {
      return Promise.resolve(cloudPlugin.get({ key: 'primal_knight_save_v1' })).then(function (r) { return (r && r.value) || null; });
    },
    put: function (raw) { return Promise.resolve(cloudPlugin.set({ key: 'primal_knight_save_v1', value: raw })); }
  } : null;

  window.PKPlatform = {
    native: native,
    cloud: cloud,
    event: function (name, detail) {
      detail = detail || {};
      try { window.dispatchEvent(new CustomEvent('pk:' + name, { detail: detail })); } catch (e) {}
      if (!native) return;
      if (name === 'saved') mirrorSave(detail.raw);
      if (name === 'levelUp') haptic('MEDIUM');
      if (name === 'milestone') haptic('HEAVY');
      report(achievementId(name, detail));
    }
  };
})();
