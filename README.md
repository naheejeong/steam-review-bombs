# Steam review bombs: data and code

Data and code for "Complaint targets and continued play after Steam review bombs".
Reviews were pulled on 2026-12-10 from Valve's public `IUserReviewsService/GetAppReviews`
API for 18 review-bomb episodes: English, all purchase types, off-topic reviews included,
every review created in each episode window.

## Folders

| Folder | Public? | What it holds |
|---|---|---|
| `manifest/` | yes (except `pilot_review_ids.txt`) | The plan frozen **before** the pull: episode windows, API settings, pilot review IDs to set aside, the random seed for the 5,000-per-episode cap, the planned pull date (`manifest.json`, readable copy `manifest.md`). `manifest.sha256` is its hash, `pull_report.csv` the per-episode counts after the pull, `raw_files.sha256` the hashes of the raw files. |
| `code/` | yes | Every script, in the order they run (below), and `requirements.txt`. Python 3.13. |
| `shared/` | yes | The de-identified dataset: `reviews.csv.gz` (one row per review) and `sample_flow.csv` (counts at each cleaning step). |
| `docs/` | yes | `codebook.md` (every variable: type, units, range, descriptives, missing data, derivation), `privacy.md` (how reviewers are protected and why) and `data_access.md` (which fields are public or private, and regulatory scope). |
| `private/` | **no**, gitignored | Raw API responses with real Steam IDs and full review text, pull progress files, and `salt.txt`, the secret key for the hashes. Never commit or share. |

## Workflow

| Step | Script | Reads | Writes |
|---|---|---|---|
| 1. Freeze the plan | `code/make_manifest.py` | pilot files | `manifest/` |
| 2. Pull | `code/pull_reviews.py` | `manifest/` | `private/raw/` |
| 3. Verify the pull | `code/verify_pull.py` | `private/raw/` | `manifest/pull_report.csv` |
| 4. Clean, cap, de-identify | `code/make_shareable.py` | `private/raw/`, `private/salt.txt` | `shared/` |
| 5. Codebook | `code/make_codebook.py` | `shared/` | `docs/codebook.md` |
| 6. Leak test (run before every commit) | `code/check_shareable.py` | `private/raw/`, `shared/` | pass or fail |

Still to come: complaint-target coding (LLMs, then human validation) and the analyses.
Labels will be added to `shared/` as a separate file keyed on `review_id`.

## Reproducing

Steps 4 to 6 can be re-run by anyone who has `private/`. Others can reproduce every
planned analysis from `shared/`, because the models use its variables at the resolution given there. The raw pull itself cannot be repeated exactly, because Steam
reviews are edited, deleted and re-voted over time. The frozen manifest, the pull script
and the raw-file hashes document exactly how it was made.

```
pip install -r code/requirements.txt
cd code
python make_shareable.py --manifest ../manifest/manifest.json --raw ../private/raw --salt ../private/salt.txt --out ../shared
python make_codebook.py --data ../shared/reviews.csv.gz --flow ../shared/sample_flow.csv --out ../docs/codebook.md
python check_shareable.py --raw ../private/raw --shared ../shared
```

## What is not shared, and why

Review text, dates, exact playtimes, exact review counts, real Steam account IDs and Steam
review IDs. Steam review pages are public and show these fields, so any of them given exactly
could lead back to the reviewer's profile. Playtime at review is shared on the log scale the
models use, and review counts in bins (`docs/privacy.md`). Researchers who need the text can request it from the author.

## Terms and license

Steam data belongs to Valve ([Steam Web API Terms of Use](https://steamcommunity.com/dev/apiterms)).
This repository shares only derived, de-identified variables. The code is released under the
MIT License (see `LICENSE`).
