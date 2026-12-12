# Primal Knight – Onslaught: working rules

Static browser game (no build step) served by GitHub Pages from `main` at
https://hdog960.github.io/Primal-Knight/. The owner plays it as an iPhone
Home Screen web app, in **portrait** (landscape must also work). Pushing to `main`
ships to players.

## Shipping (every push to main)

1. `python3 tools/stamp-build.py [x.y.z]` — stamps one new build id into
   `<meta name="pk-build">`, `game.js?v=`, `audio.js?v=`, `style.css?v=` and the title-bar
   `ALPHA x.y.z` (tests accept any release there). Installed Home Screen
   copies compare pk-build with the live site and update themselves (silently
   between sieges, via an "Update ready" button during a siege). **A push without
   a new stamp never reaches installed copies.**
2. Run the tests (below). All must pass.
3. Check the change in a phone-sized browser if it touches layout or rendering:
   393×852 and 375×667 portrait first, then 844×390 landscape. Check a dark
   territory too (e.g. Tier IV): raise `unlockedTier`/`selectedTier` in a test save.
4. Commit with a plain message describing the player-visible change, push, then
   confirm the Actions runs and the Pages deploy succeeded (`gh run list -R hdog960/Primal-Knight`).

## Tests

- Fast: `node --check game.js && for t in tests/*.js; do node "$t" || echo "FAIL $t"; done`
- `tests/first-watch-siege-pressure.js` is a long simulation (~5 min); give it time.
- Many older tests assert on source text. Prefer tests that run the engine or the
  real page; when a layout change trips a text-pinning test, loosen the assertion
  to the intent (e.g. `assetVersionAtLeast`) rather than reverting the fix.

## Layout notes

- Portrait battle: `#battlefield` is a grid stack (HUD, milestone, patrol ribbon, 16:9
  scene, ability/level tags, Siege Guard line, then controls docked at the bottom).
  No backdrop image around the scene. Combat announcements and the pause panel
  share the scene's grid cell. Rules live at the end of `style.css`.
- Enemy art: `assets/units/<type>.png` strips of 7 frames (0-5 walk, 6 action pose), painted by code in
  `art/sprites/` (`python3 art/sprites/build.py [unit]`; `preview.py unit` for a zoomed check). Bosses and
  the ogre paint at 1.5x (`res=1.5`), so `unitScale()` gives them smaller factors. After regenerating, bump
  `UNIT_ART_VERSION` in game.js (sw.js caches art by URL). `unitFrame()`/`unitActionPose()` pick frames.
- Sound: `audio.js` (loaded before game.js, stamped `?v=` like game.js) synthesizes all effects and music
  with Web Audio; game.js calls it only through `sfx()`. Music mode is set once a second from run state.
- Tour: `tutorialSteps` in game.js (8 steps, localStorage `primal_knight_tutorial_v1`); never runs under
  `__PK_TEST__`; Settings → REPLAY GUIDE.
- Art: the hero and bow are painted into `assets/foreground.png` (the bow was
  repainted by hand in Dec 2026, grip ~(604,334), arrow tip ~(628,333)); never draw a
  second hero/bow over them. Hero shots are simulated from (496,390); the renderer
  blends new arrows from the bow tip. Do not move the simulated origin: it changes balance. `foreground_source.png` is the untouched original
  (it still contains baked landscape patches). Each territory's ground continues
  under the battlements via `territoryGroundStrip()`.

- Short landscape (`orientation:landscape and max-height:460px`): the five hubs are a
  right-hand rail, the 960×540 canvas is bottom-anchored (wall, hero and skill bar
  always visible; up to ~20% of sky trimmed), battle controls sit bottom-right and
  hero/ability tags bottom-left so the canvas skill bar stays clear. Rules live at the
  end of `style.css`.
- `game.js` exposes `window.__PK_UPDATE_HOOKS__` (`busy`, `save`) for the updater in
  `index.html`. Keep it accurate if run phases change.
- Offline: `sw.js` keeps pages network-first and never touches `?check=` requests, so the
  updater always sees the live build. Bump `CACHE` in sw.js to purge old caches.
- Game Center: at most 100 achievements / 1,000 points per game, so `achievementId()` in platform.js
  reports a curated 73 (open each tier, wave 10,000 per tier, Tier I waves 10/50, hero levels); game.js
  sends `tierUnlocked` and, once after load, `progress` so earlier progress is reported.
  `store/game-center-achievements.csv` must match (tests/offline-platform.js). Store material: `store/README.md`.
- Chamber banners: `chamber_art.py [name…]` composites `assets/chambers/<tab>.webp` from
  `art/source_composition.png`; Treasury has its own (`treasury`).
- Native app groundwork: `platform.js` (loaded before game.js) receives
  `platformEvent('saved'|'levelUp'|'milestone', …)` from game.js. On the web it only
  dispatches `pk:<name>` DOM events. Station/hero shots are drawn from painted launch
  points via `paintedLaunchPoint()` (visual only).

- Save & Sync (Settings, `renderSaveTransferPanel()`): a transfer code is the verified backup,
  deflated and base64url'd as `PKSAVE1-z…` (`encodeTransferCode`/`decodeTransferCode`; loads go through
  `inspectBackupImport` + `applyInspectedImport`, same preview and recovery copy as a file import).
  Cloud sync (`cloudSync`, `cloudDecision`) runs only when `PKPlatform.cloud` exists (native iCloud
  key-value store, `plugins.CloudSave`); on the web it is off. Rules: push when only this device changed,
  pull when only the cloud did (never mid-siege), ask when both did (including a fresh install meeting
  an existing cloud save). Failures never touch the local save. `tests/cloud-save.js` covers it.

- Royal Treasury (Fortress → Treasury, `renderTreasury()`; lobby `#treasuryBar`): Milestone Pass
  (3 bands of 10 tiers, a step at half the gate and at the gate, free + paid lane, never expires),
  every offer $4.99: Starter Pack, Royal Charter (+10% Gold/Essence), Herald's Seal (`noads`: bonuses
  without ads, daily drop doubled, 2 h War Banner on purchase), and each pass.
  Prices in `TREASURY_PRODUCTS` are fallbacks; the store's own prices win. Purchases go through
  `PKPlatform.store`, ads through `PKPlatform.ads` (native only; see platform.js for the plugin
  contract). Optional ad bonuses: spoils (+50% of a siege, capped at 5 min of its income, 3/day),
  War Banner (+25% Gold/Essence, 30 min per ad, 2/day, bank 2 h, burns while fighting), daily drop.
  All siege Gold/Essence/Knowledge passes through `boostIncome()`, which is exactly 1x with no Charter
  or banner, so balance tests are unaffected. Save fields: `purchases`, `passClaims`, `treasury`
  (`normalizeTreasury()`). `tests/treasury.js` covers it.

## Balance notes

- Tier gates: `tierAdvanceWaves` in game.js (Tier I 100, +50 per tier to 500, then 500).
  `reconcileTierGates()` unlocks straight from `p.bestByTier` (on load and after each wave),
  so a gate need not be a milestone wave; `tierMilestone()` still tags `unlockNext` when one is.
  Saves written before Dec 2026 (no `workshop` field, see `legacyGateSave`) keep the old
  "Tier XVI wave 20 → Tier XVII" rule.
- Older First Watch scenario tests set `window.__PK_LEGACY_GATES__` to replay the old gate
  schedule: they verify features, not pacing. New pacing assertions belong in smoke.js.
- Passives are archetypes with trade-offs (`passiveArrowFactor`, `passiveWallFactor`, plus
  hunter crit/elite and conductor lightning/station-rate bonuses). The Tier XXX safety test
  in balance.js must stay red for an unprepared maxed build.
- Checkpoints: every 500 waves cleared (`CHECKPOINT_STEP`, `checkpointTop()` from `p.bestByTier`) and
  nowhere else; named `waystonesAt` count only on that grid (`restartWaystones()`), so 100/250 are
  landmarks, not restarts. No save field. Route-guide fixture tests set `window.__PK_LEGACY_WAYSTONES__`
  (all named waystones, no grid); checkpoints-every-500.js covers the rule.
- Royal Workshop (`workshopData`, `ws()`): uncapped Gold sink, +0.75%/rank, ×1.09 price.
- Balance model (Dec 2026): `tools/progression-model.js` plays the real engine along one build path
  (stage 0 fresh, 1 midgame = `rampMidRanks`, 2 every cap). Modes: `gates` (stage needed for each gate,
  tested as the last 25 waves back to back), `deep` (wave 10,000), `economy` (income, costs, hours per
  stage). Targets: gates rise from 0.24 (Tier I) to 1.40 (Tier XXIX); wave 10,000 from 1.17 to 1.97;
  fresh to maxed about 3,600 hours at 1x (about 1,200 real hours at 3x). Re-fit when combat or prices change.
- Enemy strength: `tierStrength` (per tier) multiplies enemy health (via `tierThreat`) and wall damage.
  Health alone cannot gate late tiers: big walls outlast unkillable enemies.
- Deep waves: `deepWavePressure` (per tier, >= 1) scales `outerDepthPressure` by 1+(M-1)*depth^2; it
  replaced the old outer-tier ramp. Difficulty only rises with depth (smoke.js checks it).
- Prices: `costRamp(id,rank,cap)` multiplies capped Gold/Essence/Knowledge upgrades along each upgrade's
  own path (`rampMidRanks`, `costRampKnots`, 10^value). `trainCostAt` is the only training price formula:
  shops, planners and batch buys must use it. Sigil prices are not ramped. Tests price ranks through
  the `trainCostAt` test hook, never a copied formula.
- Battle speed: 1x/2x/3x (`BATTLE_SPEEDS`); at 3x each frame runs as two half-steps.
- `tools/pacing-sim.js` plays the real engine with a greedy bot (`PK_PROGRESS=1` prints every
  siege; `PK_GAME=path` compares another build; `PK_SIEGE_CAP_MIN` sets the siege length, use
  ~240 now that checkpoints are 500 waves apart). Run at 1× speed only. Finding (Dec 2026): a
  greedy spender clears early tiers as fast as waves spawn (~10.6 s/wave), so long-term
  pacing is set by deep waves and checkpoint (waystone) spacing, not by tier gates.

## Docs

- Keep the README short and current. Do not prepend long dated checkpoint essays;
  put a short entry in `CHANGELOG.md` instead. The old progress log is `docs/HISTORY.md`.
- `docs/` holds historical design and release notes; `docs/VISION.md` is the design intent.
