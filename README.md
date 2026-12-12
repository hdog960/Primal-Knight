# Primal Knight – Onslaught

One auto-firing knight defends a fortress wall against endless monster waves. Pick a
difficulty tier, survive as long as you can, and spend what you earn on Hero, Power,
Gear and Fortress upgrades. Built for iPhone (portrait and landscape); progress is
saved on the device.

**Play:** https://hdog960.github.io/Primal-Knight/ — add it to the Home Screen. Installed
copies update themselves after each release and keep working offline.

## Status

Late alpha. All core systems work (30 territories, upgrades, gear, runes, saves) and
100+ automated tests pass. Every screen had a polish pass in Dec 2026 (portrait 393/375,
landscape 844). Remaining before beta needs the owner: real playtesting, including the
late-game balance of Tiers XVII–XXX, which no person has played yet. Goal: release on the
iPhone App Store.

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
| `store/` | App Store material: screenshots, achievement list and images, privacy policy draft (see `store/README.md`) |
| `tools/art/` | Scripts for the app icon, store screenshots, achievement images |
| `docs/` | Design notes, `VISION.md`, and `HISTORY.md` (old progress log) |

## App Store readiness

- Done: offline play, auto-updating web build, platform bridge, 73 curated Game Center
  achievements (Game Center allows 100) with their images, save events for a native/iCloud
  mirror, iCloud save sync, the Royal Treasury (six $4.99 products, optional rewarded ads)
  waiting on native plugins, the 1024×1024 app icon (`assets/app-icon-1024.png`), five
  6.9-inch store screenshots, listing text and a privacy policy draft.
- Needs the owner: Apple Developer account, a Mac with Xcode for the Capacitor wrapper
  (CloudSave, Store and RewardedAds plugins), an ad network choice, the finished privacy
  policy, and creating the products and achievements in App Store Connect.

## Changes and rules

- Release notes: [CHANGELOG.md](CHANGELOG.md)
- Development and release rules: [CLAUDE.md](CLAUDE.md)
