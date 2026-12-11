# Steam review-bomb data: download code

Shared as data plus scripts. Steam's review data changes over time (edits, deletions,
vote flips), so the raw files are the record; the scripts show exactly how they were made.

## Files

- `make_manifest.py`: built the frozen pre-download manifest in `../manifest/` (episode
  windows, API parameters, pilot exclusion IDs, cap seed, planned download date). It refuses
  to run again once `manifest.json` exists. `manifest.sha256` is the hash of that file.
- `make_shareable.py`, `make_codebook.py`, `check_shareable.py`: build `shared/`, write `docs/codebook.md`, and test for leaks (see the top-level README).
- `verify_pull.py`: rebuilds per-episode counts and gaps from the raw files into `manifest/pull_report.csv`.
- `pull_reviews.py`: downloads every English review created in each core episode window
  (positive and negative, all purchase types, off-topic included) from
  `IUserReviewsService/GetAppReviews/v1`. Checks the manifest hash first. Resumable.

## Re-running the download

```
python pull_reviews.py --manifest ../manifest/manifest.json --out ../private/raw
```

Python 3.9+, standard library only. Stop it at any time; running it again resumes from
`private/raw/_state/`. `--max-minutes N` stops cleanly after N minutes; `--only ID ...` limits
the run to some episodes.

## Raw file format

`private/raw/<episode>.jsonl.gz`, one JSON object per API page:

| field | meaning |
|---|---|
| `episode`, `appid` | episode id from the manifest, Steam app id |
| `slice` | `[start, end)` Unix seconds of the time slice this page belongs to |
| `page` | page number within the slice, from 0 |
| `pulled_at_utc` | when this page was received |
| `http_status` | HTTP status of the response |
| `request` | exact parameters sent (including the cursor) |
| `body` | the API response, untouched |

Reviews are in `body.response.reviews`. The last page of each slice is empty.
A page can appear twice if the script was interrupted between writing a page and
saving its state; the cleaning step removes duplicate `recommendationid`s.

`private/raw/_logs/slices.csv` is the live progress log. Some of its rows were lost when the
script was restarted on the network drive, so it is not the record. The record is
`manifest/pull_report.csv`, rebuilt from the raw files by `verify_pull.py`: per episode, Steam's
`total_matching`, reviews received, unique reviews, positives, negatives, and any gap.
`manifest/raw_files.sha256` fixes the exact raw files. Rows of kind `probe_day` are the
one-review count probes used to decide whether a day is split into hours.

## Implementation note (not a design change)

The manifest says windows are paged in 1-day UTC slices. Days with more than 5,000
reviews are paged in 1-hour slices instead, so no cursor chain runs too deep. This changes
only how pages are requested, not which reviews are in scope.
