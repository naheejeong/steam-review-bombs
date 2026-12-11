# Codebook: shared/reviews.csv.gz

Unit of analysis: one review (one reviewer x one episode). Rows: 467,633 (222,133 negative, 245,500 positive) across 18 episodes. Built by `code/make_shareable.py` from the raw download of 2026-12-10.

Descriptives below are for **negative reviews in the capped sample** (`voted_up == 0 & in_capped_sample == 1`, n = 65,877), the main analysis sample before the edited and missing-playtime exclusions. Missing = empty cell.

## Missing data rules

- `log_playtime_at_review` is the only variable with expected missingness. Reviews missing it are excluded from models that control for playtime (complete cases); nothing is imputed.
- All other variables come straight from Steam's response and have no missing values in this download (counts below).
- Very large playtimes are kept; the log scale limits their influence.

## Why some variables are coarse

Public Steam review pages show each review's date, hours at review, hours on record and the author's review count. Exact values of these would let anyone match a row to its public review and author, so dates and total hours are left out, playtime at review is given only on the rounded log scale the models use, and the review count is binned. See docs/privacy.md.

## Variables

### `review_id`

- **Type:** string; identifier. **Units / values:** 16 hex characters.
- **Meaning:** Salted hash (HMAC-SHA256, first 16 hex) of Steam's recommendationid. Unique per row.
- **Use:** Join key for later label files only.
- Unique values: 65,877. Missing: 0.

### `reviewer_id`

- **Type:** string; identifier. **Units / values:** 16 hex characters.
- **Meaning:** Salted hash of the reviewer's Steam account ID. Same person, same hash across episodes.
- **Use:** Clustering, never as a predictor.
- Unique values: 64,692. Missing: 0.

### `episode`

- **Type:** string; categorical (18). **Units / values:** episode id from manifest.
- **Meaning:** Review-bomb episode the review was created in.
- **Use:** Fixed effects (RQ1); folds (RQ2).
- **Levels:** 18 (counts per episode in the table below). Missing: 0.

### `episode_group`

- **Type:** string; categorical (2). **Units / values:** non_product, product.
- **Meaning:** Kind of trigger for the episode (manifest).
- **Use:** Selects the 14 non-product episodes for H1.
- **Levels (n):** non_product (51,910); product (13,967). Missing: 0.

### `appid`

- **Type:** integer; categorical (17). **Units / values:** Steam app id.
- **Meaning:** Game. Helldivers 2 (553850) has two episodes.
- **Use:** Cluster for standard errors.
- **Levels:** 17 (counts per episode in the table below). Missing: 0.

### `game`

- **Type:** string; categorical (17). **Units / values:** game name.
- **Meaning:** Game name, for reading.
- **Levels:** 17 (counts per episode in the table below). Missing: 0.

### `voted_up`

- **Type:** integer; binary. **Units / values:** 1 = recommended, 0 = not recommended.
- **Meaning:** Vote at the time of the download.
- **Use:** Study population is voted_up = 0.
- **Descriptives:** share with 1 = 0.000 (0 of 65,877). Missing: 0.

### `edited`

- **Type:** integer; binary. **Units / values:** 1 = edited.
- **Meaning:** timestamp_updated differs from timestamp_created.
- **Use:** Excluded from main analyses; added back in a robustness check.
- **Descriptives:** share with 1 = 0.225 (14,807 of 65,877). Missing: 0.

### `played_again_14d`

- **Type:** integer; binary. **Units / values:** 1 = played again.
- **Meaning:** last_played at least 14 days after posting.
- **Use:** Secondary outcome (robustness).
- **Descriptives:** share with 1 = 0.793 (52,228 of 65,877). Missing: 0.

### `played_again_30d`

- **Type:** integer; binary. **Units / values:** 1 = played again.
- **Meaning:** last_played at least 30 days after posting. Coded from last_played for everyone, including reviewers who refunded (0.2% of the capped negative sample); they are excluded in a robustness check.
- **Use:** Primary outcome (RQ1, RQ2).
- **Descriptives:** share with 1 = 0.784 (51,633 of 65,877). Missing: 0.

### `played_again_90d`

- **Type:** integer; binary. **Units / values:** 1 = played again.
- **Meaning:** last_played at least 90 days after posting.
- **Use:** Secondary outcome (robustness).
- **Descriptives:** share with 1 = 0.762 (50,230 of 65,877). Missing: 0.

### `log_playtime_at_review`

- **Type:** float; continuous. **Units / values:** natural log of (1 + hours), rounded to 0.1.
- **Meaning:** log(1 + playtime_at_review / 60). Given only on this scale, rounded, so it cannot be matched to the hours shown on a public review page. For edited reviews Steam resets playtime at review to playtime at the edit.
- **Use:** Prior-playtime control, used as is.
- **Descriptives:** M = 4.73, SD = 1.84, median = 4.9, range = 0.1 to 10.6. Missing: 3.

### `playtime_at_review_missing`

- **Type:** integer; binary. **Units / values:** 1 = missing.
- **Meaning:** Steam returned no playtime_at_review.
- **Use:** Exclude from models that control for playtime.
- **Descriptives:** share with 1 = 0.000 (3 of 65,877). Missing: 0.

### `author_num_reviews_bin`

- **Type:** string; ordinal (5). **Units / values:** 1, 2-5, 6-20, 21-100, 101+.
- **Meaning:** Reviewer's total number of Steam reviews at the download, binned.
- **Use:** RQ2 feature (ordinal codes 0 to 4).
- **Levels (n):** 1 (8,481); 2-5 (20,902); 6-20 (23,462); 21-100 (11,868); 101+ (1,164). Missing: 0.

### `steam_purchase`

- **Type:** integer; binary. **Units / values:** 1 = bought on Steam.
- **Meaning:** Steam's steam_purchase flag.
- **Use:** RQ2 feature.
- **Descriptives:** share with 1 = 0.802 (52,828 of 65,877). Missing: 0.

### `received_for_free`

- **Type:** integer; binary. **Units / values:** 1 = free copy.
- **Meaning:** Steam's received_for_free flag.
- **Use:** RQ2 feature; robustness exclusion.
- **Descriptives:** share with 1 = 0.013 (876 of 65,877). Missing: 0.

### `refunded`

- **Type:** integer; binary. **Units / values:** 1 = refunded.
- **Meaning:** Steam's refunded flag.
- **Use:** Robustness exclusion.
- **Descriptives:** share with 1 = 0.002 (144 of 65,877). Missing: 0.

### `written_during_early_access`

- **Type:** integer; binary. **Units / values:** 1 = yes.
- **Meaning:** Steam's flag.
- **Descriptives:** share with 1 = 0.152 (10,000 of 65,877). Missing: 0.

### `primarily_steam_deck`

- **Type:** integer; binary. **Units / values:** 1 = yes.
- **Meaning:** Steam's primarily_steam_deck flag.
- **Use:** RQ2 feature.
- **Descriptives:** share with 1 = 0.003 (193 of 65,877). Missing: 0.

### `in_robustness_window`

- **Type:** integer; binary. **Units / values:** 1 = inside.
- **Meaning:** Created inside the stricter window (5 times baseline to start, 20% of peak to end).
- **Use:** Robustness check.
- **Descriptives:** share with 1 = 0.879 (57,885 of 65,877). Missing: 0.

### `pilot_review`

- **Type:** integer; binary. **Units / values:** 1 = pilot.
- **Meaning:** Review ID appeared in either pilot sample.
- **Use:** Excluded from confirmatory tests; added back in a sensitivity check.
- **Descriptives:** share with 1 = 0.000 (0 of 65,877). Missing: 0.

### `in_capped_sample`

- **Type:** integer; binary. **Units / values:** 1 = sampled.
- **Meaning:** In the 5,000-per-episode random sample drawn with the frozen seed (see code/make_shareable.py).
- **Use:** Defines the main analysis sample.
- **Descriptives:** share with 1 = 1.000 (65,877 of 65,877). Missing: 0.

## Played again (30 days) by episode, capped negative sample

| Episode | n | Edited | Played again 30d |
|---|---|---|---|
| hd2_psn | 5,000 | 48% | 79% |
| skyrim_mods | 5,000 | 12% | 72% |
| gtav_openiv | 5,000 | 19% | 88% |
| apex_bp | 5,000 | 13% | 82% |
| gowr_psn | 324 | 35% | 56% |
| wt_economy | 5,000 | 22% | 81% |
| tww3_dlc | 3,413 | 26% | 94% |
| payday2_mtx | 5,000 | 18% | 75% |
| vrchat_eac | 5,000 | 22% | 88% |
| bluearchive_pity | 2,223 | 17% | 65% |
| bl2_epic | 1,540 | 18% | 60% |
| rl_epic | 2,742 | 21% | 72% |
| tf2_bots | 5,000 | 10% | 76% |
| partyanimals_ai | 1,668 | 7% | 5% |
| hd2_nerfs | 3,214 | 47% | 94% |
| poe2_02 | 5,000 | 29% | 86% |
| ror2_sots | 1,985 | 14% | 74% |
| hunt_1896 | 3,768 | 29% | 80% |

These are descriptive only and do not involve complaint targets, which are not yet coded.

## Missing data by variable

| Variable | Missing (capped negatives) | Missing (all rows) |
|---|---|---|
| `review_id` | 0 | 0 |
| `reviewer_id` | 0 | 0 |
| `episode` | 0 | 0 |
| `episode_group` | 0 | 0 |
| `appid` | 0 | 0 |
| `game` | 0 | 0 |
| `voted_up` | 0 | 0 |
| `edited` | 0 | 0 |
| `played_again_14d` | 0 | 0 |
| `played_again_30d` | 0 | 0 |
| `played_again_90d` | 0 | 0 |
| `log_playtime_at_review` | 3 | 20 |
| `playtime_at_review_missing` | 0 | 0 |
| `author_num_reviews_bin` | 0 | 0 |
| `steam_purchase` | 0 | 0 |
| `received_for_free` | 0 | 0 |
| `refunded` | 0 | 0 |
| `written_during_early_access` | 0 | 0 |
| `primarily_steam_deck` | 0 | 0 |
| `in_robustness_window` | 0 | 0 |
| `pilot_review` | 0 | 0 |
| `in_capped_sample` | 0 | 0 |

Rule: complete cases for models that need a variable; nothing is imputed. Only `log_playtime_at_review` has missing values.

## Distribution of `log_playtime_at_review` (capped negatives)

| ln(1 + hours) | about hours | n | |
|---|---|---|---|
| 0 to 1 | 0 to 2 | 2,644 | ########### |
| 1 to 2 | 2 to 6 | 3,531 | ############## |
| 2 to 3 | 6 to 19 | 5,144 | ##################### |
| 3 to 4 | 19 to 54 | 8,595 | ################################### |
| 4 to 5 | 54 to 147 | 13,257 | ###################################################### |
| 5 to 6 | 147 to 402 | 14,684 | ############################################################ |
| 6 to 7 | 402 to 1096 | 11,321 | ############################################## |
| 7 to 8 | 1096 to 2980 | 5,383 | ###################### |
| 8 to 20 | 2980 to max | 1,315 | ##### |

## Potentially problematic values (capped negatives)

| Check | n | Share | Handling |
|---|---|---|---|
| Edited reviews (playtime at review reset to edit time) | 14,807 | 22.5% | Excluded from main analyses; robustness check. |
| Zero playtime at review (`log_playtime_at_review` = 0) | 0 | 0.0% | None in this sample. |
| Missing playtime at review | 3 | 0.00% | Complete cases. |
| Refunded | 144 | 0.2% | Coded from last play; excluded in a robustness check. |
| Free copy | 876 | 1.3% | Robustness exclusion with one-review accounts. |
| One-review accounts (`author_num_reviews_bin` = 1) | 8,481 | 12.9% | Robustness exclusion (possible brigading accounts). |
| Party Animals: played again 30d | 79 of 1,668 | 5% | Most reviewers had stopped playing before posting; leave-one-episode-out check. |

## Derived and composite variables

- **Played again** (`played_again_30d`, and 14d / 90d): 1 if Steam's last_played is at least 30 (14, 90) days after the review was created; computed from raw timestamps before coarsening.
- **Complaint target** (added later as a separate label file keyed on `review_id`): from four binary labels (policy, studio or external, gameplay, technical). Non-product only = policy or studio is 1 and gameplay and technical are 0; product only = gameplay or technical is 1 and policy and studio are 0; mixed = at least one from each side; other = all four 0. Dummy-coded with product only as reference: `target_nonproduct`, `target_mixed` (and `target_other`, excluded from H1 and H2). Full rules in the proposal's Appendix A.
- **Praises the game** (`praise`, label file): 1 if the review praises the game in the present tense.
- **Review count ordinal code**: for RQ2 recode `author_num_reviews_bin` to `nrev_code` 0 to 4 in the order 1, 2-5, 6-20, 21-100, 101+.

## Recoding and coarsening decisions

- Duplicated review IDs (79, from overlapping pages) were dropped; one row per review.
- Pilot reviews (2,156 inside the windows) are flagged (`pilot_review`) and left out of the cap draw; never deleted.
- 5,000-per-episode cap drawn with the seed frozen in `manifest/manifest.json` before the download (`in_capped_sample`).
- Refunded reviewers are not recoded; `played_again_*` follows last_played for everyone.
- To prevent matching rows to public review pages: dates, total and recent playtime, text length and exact review counts removed; playtime at review only as ln(1 + hours) rounded to 0.1; review count binned.
- Not applicable: skip logic (no survey or questionnaire; every field comes from Steam's API or later text coding).

## Cutoffs taken from prior work

- 30 days without play as exit (churn) follows game analytics practice (Periáñez et al., 2016; Lee et al., 2019); 14 and 90 days are pre-stated checks.
- Review-bomb windows follow the study's two-step rule (3 times the 30-day median to start, below 10% of peak or 2 times baseline to end), validated against press-documented review bombs; see `manifest/manifest.md`.

## References

- Bhattacharjee, A., Berman, J. Z., & Reed, A. (2013). Tip of the hat, wag of the finger: How moral decoupling enables consumers to admire and admonish. *Journal of Consumer Research, 39*(6), 1167–1184.
- Lee, E., et al. (2019). Game data mining competition on churn prediction and survival analysis using commercial game log data. *IEEE Transactions on Games, 11*(3), 215–226.
- Lin, D., Bezemer, C.-P., Zou, Y., & Hassan, A. E. (2019). An empirical study of game reviews on the Steam platform. *Empirical Software Engineering, 24*, 170–207.
- Pangakis, N., Wolken, S., & Fasching, N. (2023). Automated annotation with generative AI requires validation (arXiv:2306.00176).
- Periáñez, Á., Saas, A., Guitart, A., & Magne, C. (2016). Churn prediction in mobile social games: Towards a complete assessment using survival ensembles. *IEEE DSAA 2016*.

## Sample flow

From `shared/sample_flow.csv`:

| episode | pages | reviews_received | duplicates_dropped | unique_reviews | positive | negative | negative_pilot_set_aside | negative_eligible_for_cap | capped_sample | capped_sample_edited | capped_sample_unedited | negative_edited | negative_missing_playtime_at_review |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hd2_psn | 2,676 | 253,020 | 65 | 252,955 | 180,110 | 72,845 | 400 | 72,445 | 5,000 | 2,391 | 2,609 | 34,256 | 0 |
| skyrim_mods | 104 | 9,632 | 0 | 9,632 | 4,238 | 5,394 | 351 | 5,043 | 5,000 | 580 | 4,420 | 640 | 1 |
| gtav_openiv | 354 | 30,367 | 1 | 30,366 | 4,911 | 25,455 | 0 | 25,455 | 5,000 | 958 | 4,042 | 4,737 | 7 |
| apex_bp | 208 | 15,494 | 1 | 15,493 | 3,054 | 12,439 | 0 | 12,439 | 5,000 | 662 | 4,338 | 1,684 | 0 |
| gowr_psn | 51 | 3,654 | 0 | 3,654 | 2,984 | 670 | 346 | 324 | 324 | 114 | 210 | 208 | 0 |
| wt_economy | 580 | 45,955 | 6 | 45,949 | 8,475 | 37,474 | 0 | 37,474 | 5,000 | 1,115 | 3,885 | 8,453 | 0 |
| tww3_dlc | 101 | 6,244 | 0 | 6,244 | 2,432 | 3,812 | 399 | 3,413 | 3,413 | 875 | 2,538 | 998 | 0 |
| payday2_mtx | 159 | 13,761 | 1 | 13,760 | 3,902 | 9,858 | 0 | 9,858 | 5,000 | 887 | 4,113 | 1,711 | 4 |
| vrchat_eac | 238 | 18,953 | 2 | 18,951 | 3,612 | 15,339 | 0 | 15,339 | 5,000 | 1,088 | 3,912 | 3,403 | 0 |
| bluearchive_pity | 32 | 2,403 | 0 | 2,403 | 180 | 2,223 | 0 | 2,223 | 2,223 | 377 | 1,846 | 377 | 0 |
| bl2_epic | 49 | 3,733 | 0 | 3,733 | 1,933 | 1,800 | 260 | 1,540 | 1,540 | 278 | 1,262 | 320 | 0 |
| rl_epic | 41 | 3,388 | 0 | 3,388 | 646 | 2,742 | 0 | 2,742 | 2,742 | 568 | 2,174 | 568 | 0 |
| tf2_bots | 349 | 26,372 | 3 | 26,369 | 11,082 | 15,287 | 0 | 15,287 | 5,000 | 475 | 4,525 | 1,544 | 0 |
| partyanimals_ai | 22 | 1,710 | 0 | 1,710 | 42 | 1,668 | 0 | 1,668 | 1,668 | 113 | 1,555 | 113 | 0 |
| hd2_nerfs | 116 | 8,710 | 0 | 8,710 | 5,096 | 3,614 | 400 | 3,214 | 3,214 | 1,504 | 1,710 | 1,686 | 0 |
| poe2_02 | 147 | 11,854 | 0 | 11,854 | 6,094 | 5,760 | 0 | 5,760 | 5,000 | 1,468 | 3,532 | 1,717 | 0 |
| ror2_sots | 65 | 5,084 | 0 | 5,084 | 3,099 | 1,985 | 0 | 1,985 | 1,985 | 275 | 1,710 | 275 | 0 |
| hunt_1896 | 89 | 7,378 | 0 | 7,378 | 3,610 | 3,768 | 0 | 3,768 | 3,768 | 1,079 | 2,689 | 1,079 | 0 |
| TOTAL | 5,381 | 467,712 | 79 | 467,633 | 245,500 | 222,133 | 2,156 | 219,977 | 65,877 | 14,807 | 51,070 | 63,769 | 12 |

## Not in this file

Review text and its length, dates and times, exact playtimes, exact review counts, real Steam account IDs and Steam review IDs are kept only in the private raw files. Complaint-target labels will be added as a separate file after coding.
