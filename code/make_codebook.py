"""Write docs/codebook.md: every variable in shared/reviews.csv.gz with its type, units,
range, descriptives, missing data and how it was derived.

Usage:
    python make_codebook.py --data ../shared/reviews.csv.gz --flow ../shared/sample_flow.csv --out ../docs/codebook.md

Descriptives are computed from the data each time, so the codebook always matches the file.
"""
import argparse
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--data", required=True)
ap.add_argument("--flow", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

# name: (data type, variable type, units / values, description and derivation, recommended use)
META = {
    "review_id": ("string", "identifier", "16 hex characters", "Salted hash (HMAC-SHA256, first 16 hex) of Steam's recommendationid. Unique per row.", "Join key for later label files only."),
    "reviewer_id": ("string", "identifier", "16 hex characters", "Salted hash of the reviewer's Steam account ID. Same person, same hash across episodes.", "Clustering, never as a predictor."),
    "episode": ("string", "categorical (18)", "episode id from manifest", "Review-bomb episode the review was created in.", "Fixed effects (RQ1); folds (RQ2)."),
    "episode_group": ("string", "categorical (2)", "non_product, product", "Kind of trigger for the episode (manifest).", "Selects the 14 non-product episodes for H1."),
    "appid": ("integer", "categorical (17)", "Steam app id", "Game. Helldivers 2 (553850) has two episodes.", "Cluster for standard errors."),
    "game": ("string", "categorical (17)", "game name", "Game name, for reading.", ""),
    "voted_up": ("integer", "binary", "1 = recommended, 0 = not recommended", "Vote at the time of the download.", "Study population is voted_up = 0."),
    "edited": ("integer", "binary", "1 = edited", "timestamp_updated differs from timestamp_created.", "Excluded from main analyses; added back in a robustness check."),
    "played_again_14d": ("integer", "binary", "1 = played again", "last_played at least 14 days after posting.", "Secondary outcome (robustness)."),
    "played_again_30d": ("integer", "binary", "1 = played again", "last_played at least 30 days after posting. Coded from last_played for everyone, including reviewers who refunded (0.2% of the capped negative sample); they are excluded in a robustness check.", "Primary outcome (RQ1, RQ2)."),
    "played_again_90d": ("integer", "binary", "1 = played again", "last_played at least 90 days after posting.", "Secondary outcome (robustness)."),
    "log_playtime_at_review": ("float", "continuous", "natural log of (1 + hours), rounded to 0.1", "log(1 + playtime_at_review / 60). Given only on this scale, rounded, so it cannot be matched to the hours shown on a public review page. For edited reviews Steam resets playtime at review to playtime at the edit.", "Prior-playtime control, used as is."),
    "playtime_at_review_missing": ("integer", "binary", "1 = missing", "Steam returned no playtime_at_review.", "Exclude from models that control for playtime."),
    "author_num_reviews_bin": ("string", "ordinal (5)", "1, 2-5, 6-20, 21-100, 101+", "Reviewer's total number of Steam reviews at the download, binned.", "RQ2 feature (ordinal codes 0 to 4)."),
    "steam_purchase": ("integer", "binary", "1 = bought on Steam", "Steam's steam_purchase flag.", "RQ2 feature."),
    "received_for_free": ("integer", "binary", "1 = free copy", "Steam's received_for_free flag.", "RQ2 feature; robustness exclusion."),
    "refunded": ("integer", "binary", "1 = refunded", "Steam's refunded flag.", "Robustness exclusion."),
    "written_during_early_access": ("integer", "binary", "1 = yes", "Steam's flag.", ""),
    "primarily_steam_deck": ("integer", "binary", "1 = yes", "Steam's primarily_steam_deck flag.", "RQ2 feature."),
    "in_robustness_window": ("integer", "binary", "1 = inside", "Created inside the stricter window (5 times baseline to start, 20% of peak to end).", "Robustness check."),
    "pilot_review": ("integer", "binary", "1 = pilot", "Review ID appeared in either pilot sample.", "Excluded from confirmatory tests; added back in a sensitivity check."),
    "in_capped_sample": ("integer", "binary", "1 = sampled", "In the 5,000-per-episode random sample drawn with the frozen seed (see code/make_shareable.py).", "Defines the main analysis sample."),
}

df = pd.read_csv(a.data, compression="gzip")
flow = pd.read_csv(a.flow)
assert list(df.columns) == list(META), "codebook out of step with data columns"

L = ["# Codebook: shared/reviews.csv.gz", "",
     f"Unit of analysis: one review (one reviewer x one episode). Rows: {len(df):,} "
     f"({int((df.voted_up == 0).sum()):,} negative, {int((df.voted_up == 1).sum()):,} positive) across "
     f"{df.episode.nunique()} episodes. Built by `code/make_shareable.py` from the raw download of 2026-12-10.", "",
     "Descriptives below are for **negative reviews in the capped sample** (`voted_up == 0 & in_capped_sample == 1`, "
     f"n = {int(((df.voted_up == 0) & (df.in_capped_sample == 1)).sum()):,}), the main analysis sample before the "
     "edited and missing-playtime exclusions. Missing = empty cell.", "",
     "## Missing data rules", "",
     "- `log_playtime_at_review` is the only variable with expected missingness. Reviews missing it are excluded from models that control for playtime (complete cases); nothing is imputed.",
     "- All other variables come straight from Steam's response and have no missing values in this download (counts below).",
     "- Very large playtimes are kept; the log scale limits their influence.", "",
     "## Why some variables are coarse", "",
     "Public Steam review pages show each review's date, hours at review, hours on record and the author's review count. "
     "Exact values of these would let anyone match a row to its public review and author, so dates and total hours are left out, "
     "playtime at review is given only on the rounded log scale the models use, and the review count is binned. See docs/privacy.md.", "",
     "## Variables", ""]
s = df[(df.voted_up == 0) & (df.in_capped_sample == 1)]
for col, (dtype, vtype, units, desc, use) in META.items():
    x = s[col]
    miss = int(x.isna().sum())
    L.append(f"### `{col}`")
    L.append("")
    L.append(f"- **Type:** {dtype}; {vtype}. **Units / values:** {units}.")
    L.append(f"- **Meaning:** {desc}")
    if use:
        L.append(f"- **Use:** {use}")
    if vtype.startswith(("continuous", "count")):
        L.append(f"- **Descriptives:** M = {x.mean():.2f}, SD = {x.std():.2f}, median = {x.median():.1f}, "
                 f"range = {x.min():g} to {x.max():g}. Missing: {miss:,}.")
    elif vtype == "binary":
        L.append(f"- **Descriptives:** share with 1 = {x.mean():.3f} ({int(x.sum()):,} of {int(x.notna().sum()):,}). Missing: {miss:,}.")
    elif vtype.startswith(("categorical", "ordinal")):
        vc = x.value_counts(sort=False)
        if col == "author_num_reviews_bin":
            vc = vc.reindex(["1", "2-5", "6-20", "21-100", "101+"])
        if len(vc) <= 6:
            L.append("- **Levels (n):** " + "; ".join(f"{k} ({v:,})" for k, v in vc.items()) + f". Missing: {miss:,}.")
        else:
            L.append(f"- **Levels:** {x.nunique()} (counts per episode in the table below). Missing: {miss:,}.")
    elif vtype == "date":
        L.append(f"- **Range:** {x.min()} to {x.max()}. Missing: {miss:,}.")
    else:
        L.append(f"- Unique values: {x.nunique():,}. Missing: {miss:,}.")
    L.append("")

L += ["## Played again (30 days) by episode, capped negative sample", "",
      "| Episode | n | Edited | Played again 30d |", "|---|---|---|---|"]
for ep, g in s.groupby("episode", sort=False):
    L.append(f"| {ep} | {len(g):,} | {g.edited.mean():.0%} | {g.played_again_30d.mean():.0%} |")
L += ["", "These are descriptive only and do not involve complaint targets, which are not yet coded.", ""]

# missing data table
L += ["## Missing data by variable", "", "| Variable | Missing (capped negatives) | Missing (all rows) |", "|---|---|---|"]
for col in META:
    L.append(f"| `{col}` | {int(s[col].isna().sum()):,} | {int(df[col].isna().sum()):,} |")
L += ["", "Rule: complete cases for models that need a variable; nothing is imputed. Only `log_playtime_at_review` has missing values.", ""]

# distribution of the control
lp = s["log_playtime_at_review"].dropna()
L += ["## Distribution of `log_playtime_at_review` (capped negatives)", "",
      "| ln(1 + hours) | about hours | n | |", "|---|---|---|---|"]
edges = [0, 1, 2, 3, 4, 5, 6, 7, 8, 20]
cnt = pd.cut(lp, edges, right=False).value_counts(sort=False)
for (iv, n) in cnt.items():
    lo, hi = iv.left, iv.right
    L.append(f"| {lo:g} to {hi:g} | {round(float(pd.Series([lo]).apply(lambda v: __import__('math').expm1(v)).iloc[0]))} to {round(__import__('math').expm1(hi)) if hi < 20 else 'max'} | {n:,} | {'#' * max(1, round(60 * n / cnt.max())) if n else ''} |")
L += [""]

# problematic values
L += ["## Potentially problematic values (capped negatives)", "",
      "| Check | n | Share | Handling |", "|---|---|---|---|",
      f"| Edited reviews (playtime at review reset to edit time) | {int(s.edited.sum()):,} | {s.edited.mean():.1%} | Excluded from main analyses; robustness check. |",
      f"| Zero playtime at review (`log_playtime_at_review` = 0) | {int((s.log_playtime_at_review == 0).sum()):,} | {(s.log_playtime_at_review == 0).mean():.1%} | {'None in this sample.' if (s.log_playtime_at_review == 0).sum() == 0 else 'Kept; plausible for barely-played reviewers.'} |",
      f"| Missing playtime at review | {int(s.playtime_at_review_missing.sum()):,} | {s.playtime_at_review_missing.mean():.2%} | Complete cases. |",
      f"| Refunded | {int(s.refunded.sum()):,} | {s.refunded.mean():.1%} | Coded from last play; excluded in a robustness check. |",
      f"| Free copy | {int(s.received_for_free.sum()):,} | {s.received_for_free.mean():.1%} | Robustness exclusion with one-review accounts. |",
      f"| One-review accounts (`author_num_reviews_bin` = 1) | {int((s.author_num_reviews_bin == '1').sum()):,} | {(s.author_num_reviews_bin == '1').mean():.1%} | Robustness exclusion (possible brigading accounts). |",
      f"| Party Animals: played again 30d | {int(s[s.episode=='partyanimals_ai'].played_again_30d.sum()):,} of {int((s.episode=='partyanimals_ai').sum()):,} | {s[s.episode=='partyanimals_ai'].played_again_30d.mean():.0%} | Most reviewers had stopped playing before posting; leave-one-episode-out check. |",
      ""]

# composites, recoding, cutoffs, references
L += ["## Derived and composite variables", "",
      "- **Played again** (`played_again_30d`, and 14d / 90d): 1 if Steam's last_played is at least 30 (14, 90) days after the review was created; computed from raw timestamps before coarsening.",
      "- **Complaint target** (added later as a separate label file keyed on `review_id`): from four binary labels (policy, studio or external, gameplay, technical). Non-product only = policy or studio is 1 and gameplay and technical are 0; product only = gameplay or technical is 1 and policy and studio are 0; mixed = at least one from each side; other = all four 0. Dummy-coded with product only as reference: `target_nonproduct`, `target_mixed` (and `target_other`, excluded from H1 and H2). Full rules in the proposal's Appendix A.",
      "- **Praises the game** (`praise`, label file): 1 if the review praises the game in the present tense.",
      "- **Review count ordinal code**: for RQ2 recode `author_num_reviews_bin` to `nrev_code` 0 to 4 in the order 1, 2-5, 6-20, 21-100, 101+.",
      "", "## Recoding and coarsening decisions", "",
      "- Duplicated review IDs (79, from overlapping pages) were dropped; one row per review.",
      "- Pilot reviews (2,156 inside the windows) are flagged (`pilot_review`) and left out of the cap draw; never deleted.",
      "- 5,000-per-episode cap drawn with the seed frozen in `manifest/manifest.json` before the download (`in_capped_sample`).",
      "- Refunded reviewers are not recoded; `played_again_*` follows last_played for everyone.",
      "- To prevent matching rows to public review pages: dates, total and recent playtime, text length and exact review counts removed; playtime at review only as ln(1 + hours) rounded to 0.1; review count binned.",
      "- Not applicable: skip logic (no survey or questionnaire; every field comes from Steam's API or later text coding).",
      "", "## Cutoffs taken from prior work", "",
      "- 30 days without play as exit (churn) follows game analytics practice (Periáñez et al., 2016; Lee et al., 2019); 14 and 90 days are pre-stated checks.",
      "- Review-bomb windows follow the study's two-step rule (3 times the 30-day median to start, below 10% of peak or 2 times baseline to end), validated against press-documented review bombs; see `manifest/manifest.md`.",
      "", "## References", "",
      "- Bhattacharjee, A., Berman, J. Z., & Reed, A. (2013). Tip of the hat, wag of the finger: How moral decoupling enables consumers to admire and admonish. *Journal of Consumer Research, 39*(6), 1167–1184.",
      "- Lee, E., et al. (2019). Game data mining competition on churn prediction and survival analysis using commercial game log data. *IEEE Transactions on Games, 11*(3), 215–226.",
      "- Lin, D., Bezemer, C.-P., Zou, Y., & Hassan, A. E. (2019). An empirical study of game reviews on the Steam platform. *Empirical Software Engineering, 24*, 170–207.",
      "- Pangakis, N., Wolken, S., & Fasching, N. (2023). Automated annotation with generative AI requires validation (arXiv:2306.00176).",
      "- Periáñez, Á., Saas, A., Guitart, A., & Magne, C. (2016). Churn prediction in mobile social games: Towards a complete assessment using survival ensembles. *IEEE DSAA 2016*.",
      ""]
L += [
      "## Sample flow", "", "From `shared/sample_flow.csv`:", "",
      "| " + " | ".join(flow.columns) + " |", "|" + "---|" * len(flow.columns)]
for _, r in flow.iterrows():
    L.append("| " + " | ".join(f"{v:,}" if isinstance(v, (int,)) or (hasattr(v, 'item') and not isinstance(v, str)) else str(v) for v in r.values) + " |")
L += ["", "## Not in this file", "",
      "Review text and its length, dates and times, exact playtimes, exact review counts, real Steam account IDs and Steam review IDs are kept only in the private raw files. "
      "Complaint-target labels will be added as a separate file after coding.", ""]
open(a.out, "w").write("\n".join(L))
print("wrote", a.out)
