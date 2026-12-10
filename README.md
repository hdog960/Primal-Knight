# Primal Knight – Onslaught

One auto-firing knight defends a fortress wall against endless monster waves. Pick a
difficulty tier, survive as long as you can, and spend what you earn on Hero, Power,
Gear and Fortress upgrades. Built for iPhone (portrait and landscape); progress is
saved on the device.

**Play:** https://hdog960.github.io/Primal-Knight/ — add it to the Home Screen. Installed
copies update themselves after each release and keep working offline.

## Status

Late alpha. All core systems work (30 territories, upgrades, gear, runes, saves) and
100+ automated tests pass. Remaining before beta: a full polish pass on every screen,
late-game balance (Tiers XVII–XXX are untested by real play), and real playtesting.
Goal: release on the iPhone App Store.

## Project layout

| Path | What it is |
| --- | --- |
| `index.html` | Page shell, Home Screen auto-updater |
| `game.js` | The whole game: simulation, rendering, menus, saves |
| `style.css` | All styling (phone rules are at the end) |
| `platform.js` | Bridge for the future native app: haptics, Game Center, save mirror |
| `sw.js` | Offline support (service worker) |
| `assets/` | Art; `foreground.png` is the wall/hero layer |
| `tests/` | Node test scripts (`node tests/<name>.js`) |
| `tools/stamp-build.py` | Run before every push (see CLAUDE.md) |
| `docs/` | Design notes, `VISION.md`, and `HISTORY.md` (old progress log) |

## App Store readiness

- Done: offline play, auto-updating web build, platform bridge with stable
  Game Center achievement ids (`pk.t<tier>.w<wave>`, `pk.level<n>`), save events
  for a native/iCloud mirror, iCloud save sync, and the Royal Treasury (Milestone
  Pass, Starter Pack, Royal Charter, optional rewarded ads) waiting on native plugins.
- To do: Capacitor wrapper project with CloudSave, Store (StoreKit) and RewardedAds
  plugins, the five products in App Store Connect, 1024×1024 app icon (current icon
  is 180 px), Apple Developer account, privacy policy and App Privacy labels (ads),
  store screenshots.

## Changes and rules

- Release notes: [CHANGELOG.md](CHANGELOG.md)
- Development and release rules: [CLAUDE.md](CLAUDE.md)
