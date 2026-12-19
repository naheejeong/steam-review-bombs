# Analysis plan

The episode windows, download settings, pilot exclusions and the 5,000 cap with seed 792359188 for negative reviews in the episodes are those in the download plan (manifest.json).

## Research questions and hypotheses

- RQ1. Do negative reviewers during a review bomb churn more or less than negative reviewers of the same game in a calm period, relative to positive reviewers in each period?
- H1 (confirmatory). Compared with positive reviewers of the same game, negative reviewers will be less likely to churn during a review bomb than during a calm period. Test: logistic regression of churn_30d on vote, period, vote x period, log playtime at review and game baselines. Supported if the odds ratio for vote x period is below 1 and its 95% CI excludes 1.
- RQ2. Among negative reviewers during a review bomb, is what they blame related to whether they churn?
- H2 (confirmatory). Negative reviewers who blame only the company, including its policies, will be less likely to churn than those who blame the game, whether alone or together with the company. Test: logistic regression of churn_30d on company only (vs game only and both together), log playtime at review and episode baselines, 14 company decision episodes. Supported if the odds ratio is below 1 and its 95% CI excludes 1.
- RQ3 (no hypothesis). Among company only negative reviewers during a review bomb, is affirming the game related to churn? Same model with affirm_game; odds ratio and 95% CI reported.

## Sample

- Episodes: the 14 with episode_group = company. The 4 with episode_group = game are exploratory only.
- Main analyses use unedited reviews with playtime at review, pilot reviews excluded.
- Positive reviewers in the episodes and all reviewers in calm periods: simple random sample of at most 5,000 per game, period and vote, seed 256507623, drawn after exclusions.
- Calm period: the 60 days ending 30 days before the episode starts. If those days fall in the game's first 3 months on Steam or contain a period flagged by the screening rule, use the 60 days starting 90 days after the episode ends. If neither qualifies, the game has no calm period and enters RQ2 and RQ3 only. Calm period reviews are downloaded with the same request settings as the episodes.
- Complaint target and affirm_game: majority of three LLMs, accepted only if, against 400 hand-coded held-out reviews (100 double coded), each reaches Cohen's kappa of at least .70 and macro F1 of at least .80. Otherwise the rubric is revised once; a label that still fails makes its test exploratory.

## Inference

Wild cluster bootstrap by game, 9,999 replications, two-sided alpha .05, Holm correction across H1 and H2. Shares, counts and, for RQ1, the excess number of negative reviewers who churned (difference in churn rates times the number of negative reviewers in the episode) are reported for every group.

## Robustness checks

Churn at 14 and 90 days; edited and pilot reviews added back; no cap; each game left out in turn; one-review accounts and free copies left out; refunded reviewers left out; stricter episode windows (in_robustness_window).

## Exploratory

H2 gap by playtime at review; policy and company kept separate; the 4 game change episodes compared with the 14 company decision episodes.
