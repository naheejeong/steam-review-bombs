# Frozen pre-pull manifest

Frozen at 2026-12-10T15:38:21+00:00 UTC. Planned pull: 2026-12-10 to 2026-12-11 (UTC).

SHA-256 of manifest.json: `bc5e30ca69a4bc881fc7a85a9e5c942973b962a835babd6d96ba1dd29070683b`

## What gets pulled

Valve's IUserReviewsService/GetAppReviews endpoint. English, every review created in the window (positive and negative), all purchase types, off-topic reviews included, 100 per page, cursor paging within 1-day UTC slices, at least 1.2 s between requests. Raw pages are saved untouched as gzip JSONL with the pull time of each page.

## Episodes (18 core, 2 reserves not pulled)

| # | Episode | App ID | Group | Primary window (UTC, inclusive) | Robustness window | English negatives (est.) |
|---|---|---|---|---|---|---|
| 1 | Helldivers 2, PSN account requirement | 553850 | non_product | 2024-05-03 to 2024-05-06 | 2024-05-03 to 2024-05-06 | 72,810 |
| 2 | Skyrim, paid mods | 72850 | non_product | 2015-04-23 to 2015-04-27 | 2015-04-23 to 2015-04-27 | 5,394 |
| 3 | GTA V, OpenIV takedown | 271590 | non_product | 2017-06-13 to 2017-06-23 | 2017-06-15 to 2017-06-20 | 25,457 |
| 4 | Apex Legends, battle pass paywall | 1172470 | non_product | 2024-07-08 to 2024-08-12 | 2024-07-09 to 2024-07-29 | 12,447 |
| 5 | God of War Ragnarok, PSN requirement | 2322010 | non_product | 2024-09-19 to 2024-09-28 | 2024-09-19 to 2024-09-23 | 670 |
| 6 | War Thunder, economy update | 236390 | non_product | 2023-05-17 to 2023-05-27 | 2023-05-17 to 2023-05-25 | 37,480 |
| 7 | Total War: Warhammer III, DLC pricing | 1142710 | non_product | 2023-08-08 to 2023-09-03 | 2023-08-11 to 2023-09-01 | 3,816 |
| 8 | PAYDAY 2, paid stat-boosting items | 218620 | non_product | 2015-10-15 to 2015-10-27 | 2015-10-15 to 2015-10-20 | 9,859 |
| 9 | VRChat, anti-cheat ends client mods | 438100 | non_product | 2022-07-25 to 2022-08-01 | 2022-07-25 to 2022-07-28 | 15,347 |
| 10 | Blue Archive, gacha pity change | 3557620 | non_product | 2026-07-26 to 2026-07-30 | 2026-07-26 to 2026-07-29 | 2,228 |
| 11 | Borderlands 2, sequel's Epic exclusivity | 49520 | non_product | 2019-04-03 to 2019-04-10 | 2019-04-03 to 2019-04-09 | 1,800 |
| 12 | Rocket League, Epic acquires the studio | 252950 | non_product | 2019-05-01 to 2019-05-05 | 2019-05-01 to 2019-05-04 | 2,742 |
| 13 | Team Fortress 2, #FixTF2 protest | 440 | non_product | 2024-06-01 to 2024-06-10 | 2024-06-03 to 2024-06-07 | 15,300 |
| 14 | Party Animals, studio AI-video contest | 1260320 | non_product | 2026-05-13 to 2026-05-15 | 2026-05-13 to 2026-05-15 | 1,668 |
| 15 | Helldivers 2, weapon balance changes | 553850 | product | 2024-08-06 to 2024-08-24 | 2024-08-06 to 2024-08-15 | 3,619 |
| 16 | Path of Exile 2, 0.2 balance update | 2694490 | product | 2025-04-04 to 2025-04-22 | 2025-04-04 to 2025-04-13 | 5,776 |
| 17 | Risk of Rain 2, Seekers of the Storm update | 632360 | product | 2024-08-27 to 2024-09-05 | 2024-08-27 to 2024-09-03 | 1,988 |
| 18 | Hunt: Showdown 1896, engine update | 594650 | product | 2024-08-15 to 2024-08-25 | 2024-08-15 to 2024-08-19 | 3,769 |
| 19 | Dragon's Dogma 2, launch MTX and performance (reserve, not pulled) | 2054970 | reserve | 2024-03-22 to 2024-03-26 | 2024-03-22 to 2024-03-24 | 10,193 |
| 20 | Dead by Daylight, TheBurntPeanut DLC fallout (reserve, not pulled) | 381210 | reserve | 2026-11-01 to 2026-11-05 | 2026-11-02 to 2026-11-04 | 2,929 |

Core total, English negatives estimated Dec 10, 2026: 222,170.

## Pilot exclusions

5,117 pilot review IDs (both pilots) plus 100 extra Helldivers 2 positives, in pilot_review_ids.txt (SHA-256 `c0793c16cfed725cfa42dc23b56b8902aa690407dd9abecc4c948bb2f1a7f6a8`). Flagged and excluded from the confirmatory tests, added back in a sensitivity check.

## Cap

5,000 reviews per episode, simple random sample, seed **792359188**, applied after exclusions in the cleaning step.

## Not done in the pull

No cleaning, deduplication, hashing of IDs, capping or labeling happens in the pull step. Those run later on copies of the raw files.
