/* Primal Knight platform bridge.
 *
 * The game calls window.PKPlatform.event(name, detail) at a few key moments:
 *   'saved'     { raw }           after every verified save (raw = saved JSON)
 *   'levelUp'   { level }
 *   'milestone' { tier, wave }    a Chronicle milestone was claimed
 *   'tierUnlocked' { tier }       a new territory opened
 *   'progress'  { unlockedTier, level, deepTiers, firstTierBest }   once after load, so achievements
 *                                 earned before the native app existed (or on another device) are reported
 *
 * On the web this only re-broadcasts a DOM CustomEvent ('pk:<name>') and does
 * nothing else. Inside a native iPhone wrapper (Capacitor), the same events
 * drive haptics, Game Center achievements and a native save mirror, and
 * window.PKPlatform.cloud gives game.js an iCloud save slot, .store in-app purchases and .ads
 * optional rewarded ads, without touching game.js. Every call is best-effort and can never throw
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
  // Game Center allows at most 100 achievements and 1,000 points per game, so only a curated set
  // is reported (73 ids, listed in store/game-center-achievements.csv):
  //   pk.tier2 … pk.tier30        open each territory (29)
  //   pk.t1.w10, pk.t1.w50        first steps in Tier I (2)
  //   pk.t1.w10000 … pk.t30.w10000  reach wave 10,000 in each territory (30)
  //   pk.level25, pk.level50, pk.level100 … pk.level1000  hero level (12)
  var LEVEL_ACHIEVEMENTS = [25, 50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000];
  function achievementId(name, detail) {
    if (name === 'tierUnlocked' && detail.tier >= 2 && detail.tier <= 30) return 'pk.tier' + detail.tier;
    if (name === 'milestone') {
      if (detail.wave === 10000 || (detail.tier === 1 && (detail.wave === 10 || detail.wave === 50))) return 'pk.t' + detail.tier + '.w' + detail.wave;
      return null;
    }
    if (name === 'levelUp' && LEVEL_ACHIEVEMENTS.indexOf(detail.level) >= 0) return 'pk.level' + detail.level;
    return null;
  }
  function progressIds(detail) {
    var ids = [], i;
    for (i = 2; i <= Math.min(30, detail.unlockedTier || 1); i++) ids.push('pk.tier' + i);
    if ((detail.firstTierBest || 0) >= 10) ids.push('pk.t1.w10');
    if ((detail.firstTierBest || 0) >= 50) ids.push('pk.t1.w50');
    (detail.deepTiers || []).forEach(function (t) { ids.push('pk.t' + t + '.w10000'); });
    LEVEL_ACHIEVEMENTS.forEach(function (l) { if ((detail.level || 0) >= l) ids.push('pk.level' + l); });
    return ids;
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

  // In-app purchases (native app only). The native project provides a Store plugin backed by
  // StoreKit: products({ ids }) -> { prices: { id: '$4.99' } }, purchase({ id }) -> { ok },
  // restore() -> { owned: [id] }. Product ids: pk.starter, pk.charter, pk.noads, pk.pass.1,
  // pk.pass.2, pk.pass.3 (all non-consumable). On the website this stays null and nothing can be bought.
  var storePlugin = plugins.Store;
  var store = native && storePlugin && storePlugin.purchase ? {
    products: function (ids) {
      return Promise.resolve(storePlugin.products({ ids: ids })).then(function (r) { return (r && r.prices) || {}; });
    },
    purchase: function (id) {
      return Promise.resolve(storePlugin.purchase({ id: id })).then(function (r) { return !!(r && r.ok); });
    },
    restore: function () {
      return Promise.resolve(storePlugin.restore()).then(function (r) { return (r && r.owned) || []; });
    }
  } : null;

  // Optional rewarded ads (native app only). The native project provides a RewardedAds plugin:
  // show({ placement }) -> { rewarded }. Placements: 'spoils', 'banner', 'drop'. The game only
  // calls it when the player taps a bonus button; it never shows an ad on its own.
  var adsPlugin = plugins.RewardedAds;
  var ads = native && adsPlugin && adsPlugin.show ? {
    show: function (placement) {
      return Promise.resolve(adsPlugin.show({ placement: placement })).then(function (r) { return !!(r && r.rewarded); });
    }
  } : null;

  window.PKPlatform = {
    native: native,
    cloud: cloud,
    store: store,
    ads: ads,
    event: function (name, detail) {
      detail = detail || {};
      try { window.dispatchEvent(new CustomEvent('pk:' + name, { detail: detail })); } catch (e) {}
      if (!native) return;
      if (name === 'saved') mirrorSave(detail.raw);
      if (name === 'levelUp') haptic('MEDIUM');
      if (name === 'milestone') haptic('HEAVY');
      if (name === 'progress') { progressIds(detail).forEach(report); return; }
      report(achievementId(name, detail));
    }
  };
})();
