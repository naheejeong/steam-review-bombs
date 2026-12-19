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
    "reviewer_id": ("string", "identifier", "16 hex characters", "Salted hash of the reviewer's Steam account ID. Same person, same hash across episodes.", "Identifies the same reviewer across episodes; never a predictor."),
    "episode": ("string", "categorical (18)", "episode id from manifest", "Review bomb (episode) the review was created in.", "Episode baseline in RQ2 and RQ3."),
    "episode_group": ("string", "categorical (2)", "company, game", "What triggered the review bomb: a company decision (a policy or the company's conduct) or a change to the game itself.", "Selects the 14 company decision review bombs used in RQ1 to RQ3; the 4 game change review bombs are exploratory."),
    "appid": ("integer", "categorical (17)", "Steam app id", "Game. Helldivers 2 (553850) has two episodes.", "Game baseline in RQ1; the cluster for the wild cluster bootstrap."),
    "game": ("string", "categorical (17)", "game name", "Game name, for reading.", ""),
    "voted_up": ("integer", "binary", "1 = recommended, 0 = not recommended", "Vote at the time of the download.", "Vote in RQ1, with positive reviewers as the reference; RQ2 and RQ3 use negative reviewers only (voted_up = 0)."),
    "edited": ("integer", "binary", "1 = edited", "timestamp_updated differs from timestamp_created.", "Excluded from main analyses; added back in a robustness check."),
    "churn_14d": ("integer", "binary", "1 = churned", "No recorded play from 14 days after the review onward (last_played earlier than 14 days after posting).", "Secondary outcome (robustness)."),
    "churn_30d": ("integer", "binary", "1 = churned", "No recorded play from 30 days after the review onward (last_played earlier than 30 days after posting). Coded from last_played for everyone, including reviewers who refunded (0.2% of the capped negative sample); they are excluded in a robustness check.", "Primary outcome (RQ1 to RQ3)."),
    "churn_90d": ("integer", "binary", "1 = churned", "No recorded play from 90 days after the review onward.", "Secondary outcome (robustness)."),
    "log_playtime_at_review": ("float", "continuous", "natural log of (1 + hours), rounded to 0.1", "log(1 + playtime_at_review / 60). Given only on this scale, rounded, so it cannot be matched to the hours shown on a public review page. For edited reviews Steam resets playtime at review to playtime at the edit.", "Playtime at review control, used as is."),
    "playtime_at_review_missing": ("integer", "binary", "1 = missing", "Steam returned no playtime_at_review.", "Exclude from models that control for playtime."),
    "author_num_reviews_bin": ("string", "ordinal (5)", "1, 2-5, 6-20, 21-100, 101+", "Reviewer's total number of Steam reviews at the download, binned.", "Robustness exclusion (one-review accounts)."),
    "steam_purchase": ("integer", "binary", "1 = bought on Steam", "Steam's steam_purchase flag.", ""),
    "received_for_free": ("integer", "binary", "1 = free copy", "Steam's received_for_free flag.", "Robustness exclusion."),
    "refunded": ("integer", "binary", "1 = refunded", "Steam's refunded flag.", "Robustness exclusion."),
    "written_during_early_access": ("integer", "binary", "1 = yes", "Steam's flag.", ""),
    "primarily_steam_deck": ("integer", "binary", "1 = yes", "Steam's primarily_steam_deck flag.", ""),
    "in_robustness_window": ("integer", "binary", "1 = inside", "Created inside the stricter window (5 times baseline to start, 20% of peak to end).", "Robustness check."),
    "pilot_review": ("integer", "binary", "1 = pilot", "Review ID appeared in either pilot sample.", "Excluded from confirmatory tests; added back in a robustness check."),
    "in_capped_sample": ("integer", "binary", "1 = sampled", "In the 5,000-per-episode random sample drawn with the seed in manifest/manifest.json (see code/make_shareable.py).", "Defines the sample of negative reviewers in the review bombs. Positive reviewers and calm period reviewers are sampled as set out in manifest/analysis_plan.md."),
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

L += ["## Churn (30 days) by episode, capped negative sample", "",
      "| Episode | n | Edited | Churn 30d |", "|---|---|---|---|"]
for ep, g in s.groupby("episode", sort=False):
    L.append(f"| {ep} | {len(g):,} | {g.edited.mean():.0%} | {g.churn_30d.mean():.0%} |")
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
      f"| Party Animals: churn 30d | {int(s[s.episode=='partyanimals_ai'].churn_30d.sum()):,} of {int((s.episode=='partyanimals_ai').sum()):,} | {s[s.episode=='partyanimals_ai'].churn_30d.mean():.0%} | Most reviewers had stopped playing before posting; leave-one-episode-out check. |",
      ""]

# composites, recoding, cutoffs, references
L += ["## Derived and composite variables", "",
      "- **Churn** (`churn_30d`, and 14d / 90d): 1 if Steam's last_played is earlier than 30 (14, 90) days after the review was created, meaning no recorded play from that point onward; computed from raw timestamps before coarsening. Its opposite is keep playing.",
      "- **Complaint target** (added later as a separate label file keyed on `review_id`): from four binary labels, two on the company side (policy, company) and two on the game side (design, technical). Company only = a company label is 1 and both game labels are 0; game only = a game label is 1 and both company labels are 0; both = at least one from each side; no target = all four 0 (left out of RQ2 and RQ3). For H2, company only is compared with game only and both together. Full rules in the proposal's Appendix A.",
      "- **Affirms the game** (`affirm_game`, label file): 1 if the review says something positive about the game as it is now, including one part of it. Positive words only about the past count as 0. Used in RQ3.",
      "", "## Recoding and coarsening decisions", "",
      "- Duplicated review IDs (79, from overlapping pages) were dropped; one row per review.",
      "- Pilot reviews (2,156 inside the windows) are flagged (`pilot_review`) and left out of the cap draw; never deleted.",
      "- 5,000-per-episode cap drawn with the seed in `manifest/manifest.json` (`in_capped_sample`).",
      "- Refunded reviewers are not recoded; `churn_*` follows last_played for everyone.",
      "- To prevent matching rows to public review pages: dates, total and recent playtime, text length and exact review counts removed; playtime at review only as ln(1 + hours) rounded to 0.1; review count binned.",
      "- Not applicable: skip logic (no survey or questionnaire; every field comes from Steam's API or later text coding).",
      "", "## Cutoffs taken from prior work", "",
      "- 30 days without play as exit (churn) follows game analytics practice (Periáñez et al., 2016; Lee et al., 2019); 14 and 90 days are robustness checks.",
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
