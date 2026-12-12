# App Store material

Everything here is ready to upload to App Store Connect once the developer account exists. The listing
text, purchases and review notes are in the "Primal KnIght: App Store page (draft)" doc.

| Path | What it is |
| --- | --- |
| `app-store-screenshots/` | 5 screenshots, 1320×2868 PNG (6.9-inch iPhone slot), captions baked in |
| `game-center-achievements.csv` | The 73 achievements the game reports: id, names, descriptions, points (860 of 1,000) |
| `game-center-achievements/` | One 1024×1024 image per achievement, named by id |
| `privacy-policy-draft.md` | Privacy policy draft; fill the [CHOOSE] parts, have it reviewed, publish as `privacy.html` |
| `../assets/app-icon-1024.png` | App icon, 1024×1024, no transparency |

## Rebuilding

- Icon: `python3 tools/art/app_icon.py . assets/app-icon-1024.png 390 212`
- Screenshots: capture the game at 440×956 CSS px, 3x (raw captures named `siege1`, `siege2`, `training`,
  `equipment`, `hero`, `atlas`), then `python3 tools/art/store_frame.py <raw_dir> store/app-store-screenshots`
- Achievement images: `python3 tools/art/terrain_export.py . <dir>`, then
  `python3 tools/art/achievement_art.py <dir> store/game-center-achievements`
- The ids come from `achievementId()` in `platform.js`; `tests/offline-platform.js` checks that the CSV
  matches what the game reports and stays inside Game Center's limits.

Fonts in the captions and badges: DejaVu Serif and DejaVu Sans (free licence that allows commercial use).
All art is the game's own.
