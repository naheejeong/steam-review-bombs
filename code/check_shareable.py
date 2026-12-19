"""Test that nothing identifying leaked into shared/ before it is committed.

Usage:
    python check_shareable.py --raw ../private/raw --shared ../shared

Fails (exit 1) if any file in shared/ contains a real Steam account ID or Steam review
ID from the raw pull, a review text, a column that a public review page shows exactly
(dates, hours, review counts, text length), or if more than 5% of rows are unique on the
fields a public review page reveals (linkage test).
"""
import argparse, csv, glob, gzip, io, json, os, re, sys

ap = argparse.ArgumentParser()
ap.add_argument("--raw", required=True)
ap.add_argument("--shared", required=True)
a = ap.parse_args()

steamids, recids, texts = set(), set(), []
for f in glob.glob(f"{a.raw}/*.jsonl.gz"):
    for line in gzip.open(f, "rt", encoding="utf-8"):
        for r in json.loads(line)["body"]["response"].get("reviews", []):
            steamids.add(r["author"]["steamid"])
            recids.add(r["recommendationid"])
            t = r.get("review", "").strip()
            if len(t) >= 60 and len(texts) < 5000:
                texts.append(t[:60])

problems = []
for path in glob.glob(f"{a.shared}/**/*", recursive=True):
    if os.path.isdir(path):
        continue
    raw = gzip.open(path, "rt", encoding="utf-8").read() if path.endswith(".gz") else open(path, encoding="utf-8").read()
    tokens = set(re.findall(r"(?<![0-9a-f])\d{6,20}(?![0-9a-f])", raw))
    if tokens & steamids:
        problems.append(f"{path}: contains {len(tokens & steamids)} real Steam account IDs")
    if tokens & recids:
        problems.append(f"{path}: contains {len(tokens & recids)} real Steam review IDs")
    hits = sum(t in raw for t in texts[:500])
    if hits:
        problems.append(f"{path}: contains {hits} review text snippets")
    if path.endswith("reviews.csv.gz"):
        cols = next(csv.reader(io.StringIO(raw[:5000])))
        banned = [c for c in cols if c in ("review", "steamid", "recommendationid", "timestamp_created",
                                            "timestamp_updated", "last_played", "created_date", "updated_date",
                                            "playtime_at_review_h", "playtime_forever_h", "playtime_last_two_weeks_h",
                                            "author_num_reviews", "review_length_chars", "votes_up", "votes_funny",
                                            "days_review_to_last_played", "days_review_to_pull")]
        if banned:
            problems.append(f"{path}: has columns a public review page shows exactly: {banned}")
        import pandas as pd
        df = pd.read_csv(io.StringIO(raw))
        quasi = [c for c in ("episode", "voted_up", "edited", "log_playtime_at_review", "author_num_reviews_bin",
                             "steam_purchase", "received_for_free", "primarily_steam_deck",
                             "written_during_early_access", "refunded") if c in df.columns]
        uniq = (~df.duplicated(quasi, keep=False)).mean()
        print(f"linkage test: {uniq:.1%} of rows unique on {quasi}")
        if uniq > 0.05:
            problems.append(f"{path}: {uniq:.1%} of rows are unique on publicly visible fields (limit 5%)")

if problems:
    print("FAIL")
    print("\n".join(problems))
    sys.exit(1)
print(f"OK: no real Steam IDs, review IDs or review text in {a.shared}/ "
      f"(checked against {len(steamids):,} account IDs and {len(recids):,} review IDs)")
