# Thumbs Down, Not Out? Steam Review Bombs and Player Churn

A review bomb happens when many players post negative reviews of a game within a few days, often to protest a decision by the company rather than the game itself. Steam can leave such reviews out of a game's summary label when it judges them off-topic. This study calls each such event an episode. It asks whether negative reviewers during a review bomb churn (stop playing) more or less than negative reviewers of the same game in a calm period, and whether what they blame, the company or the game, is related to who churns and who stays. This repository holds the data and code for the study.

## Data Overview

I collected every English review posted during 18 review-bombing episodes on Steam between 2015 and 2026, a total of 467,633 reviews. I downloaded them on December 10, 2026, through Steam's public review interface, which anyone can use without a key. Each review records whether the reviewer recommended the game, how long they had played it, and when they last played it. The study uses the 14 review bombs triggered by a company decision; the 4 triggered by a change to the game are kept for an exploratory comparison. Reviews from calm periods of the same games will be downloaded later under the plan in `manifest/analysis_plan.md`.

## Repository Content

| Folder | Contents |
|---|---|
| `manifest/` | The download plan (`manifest.json`, described in `manifest.md`). It lists the 18 episodes and their dates, the download settings and the random seed for the sample. `analysis_plan.md` sets out the research questions, hypotheses, sample and tests. `pull_report.csv` counts the reviews downloaded for each episode. |
| `shared/` | The dataset, with one row per review (`reviews.csv.gz`), and a table that counts the reviews kept at each cleaning step (`sample_flow.csv`). |
| `docs/` | `codebook.md` explains every variable. `privacy.md` explains how reviewers are protected, and `data_access.md` lists which information is public and which stays private. |
| `code/` | The Python scripts that built everything here. |

## How the data were generated

Six scripts ran in this order.

| Step | Script | What it does |
|---|---|---|
| 1 | `make_manifest.py` | Saves the download plan. |
| 2 | `pull_reviews.py` | Downloads the reviews. |
| 3 | `verify_pull.py` | Checks the download against Steam's own counts. |
| 4 | `make_shareable.py` | Cleans the reviews, draws the sample and removes identifying details. |
| 5 | `make_codebook.py` | Writes the codebook. |
| 6 | `check_shareable.py` | Confirms that no identifying information reaches the public files. |

The next stages will download calm period reviews, label what each negative review blames (company only, game only, or both) and whether it affirms the game, using large language models (LLMs) checked against human coding, and then run the analyses. The labels will be added to `shared/` as a separate file.

## Reproducing the results

Anyone can repeat the planned analyses from the files in `shared/`, because the statistical models use exactly the variables shared there. The download itself cannot be repeated exactly, because players edit, delete and re-vote their reviews over time. The plan, the download script and the fingerprints of the raw files show exactly how it was done. Researchers who also hold the private raw files can rebuild the shared files with these commands.

```
pip install -r code/requirements.txt
cd code
python make_shareable.py --manifest ../manifest/manifest.json --raw ../private/raw --salt ../private/salt.txt --out ../shared
python make_codebook.py --data ../shared/reviews.csv.gz --flow ../shared/sample_flow.csv --out ../docs/codebook.md
python check_shareable.py --raw ../private/raw --shared ../shared
```

## What is left out

Steam review pages are public, so exact details can lead back to the person who wrote a review. For that reason, the shared data leave out the review text, all dates, exact playtimes, exact review counts, and the real Steam account and review IDs. Scrambled codes (salted hashes) that cannot be reversed replace the account and review IDs. Playtime and review counts appear only in rounded form. Researchers who need the review text can request it from the author.

## Terms and license

Valve owns the Steam data, and this project uses it under the [Steam Web API Terms of Use](https://steamcommunity.com/dev/apiterms). This repository shares only derived, de-identified variables. The code is released under the MIT License (see `LICENSE`).
