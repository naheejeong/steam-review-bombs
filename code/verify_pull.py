"""Check the raw pull against Steam's own counts and the manifest estimates.

Usage:
    python verify_pull.py --manifest ../manifest/manifest.json --raw ../private/raw --out ../manifest/pull_report.csv

Reads only the raw files (never changes them). For each episode it reports:
pages, reviews received, unique review IDs, positives and negatives, reviews created
outside the window (should be 0), slices where Steam's total_matching differs from what
was received, first and last pull time, and the estimate of English negatives in the manifest.
The output has no review IDs or text, so it can be shared.
"""
import argparse, collections, csv, gzip, json

ap = argparse.ArgumentParser()
ap.add_argument("--manifest", required=True)
ap.add_argument("--raw", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
man = json.load(open(a.manifest))

rows = []
for ep in [e for e in man["episodes"] if e["pull"]]:
    w = ep["window_primary"]
    pages, recv, ids, pos, neg, outside = 0, 0, set(), 0, 0, 0
    first = last = None
    total = {}                      # slice start -> total_matching on page 0
    got = collections.Counter()     # slice start -> reviews received
    for line in gzip.open(f"{a.raw}/{ep['id']}.jsonl.gz", "rt", encoding="utf-8"):
        d = json.loads(line)
        pages += 1
        t = d["pulled_at_utc"]
        first, last = min(first or t, t), max(last or t, t)
        resp = d["body"]["response"]
        s = d["slice"][0]
        if d["page"] == 0:
            total[s] = resp.get("total_matching", 0)
        for r in resp.get("reviews", []):
            recv += 1
            got[s] += 1
            if r["recommendationid"] in ids:
                continue
            ids.add(r["recommendationid"])
            if r["voted_up"]:
                pos += 1
            else:
                neg += 1
            if not (w["date_range_start_unix"] <= r["timestamp_created"] < w["date_range_end_unix"]):
                outside += 1
    short = sum(max(total[s] - got[s], 0) for s in total)
    rows.append({
        "episode": ep["id"], "appid": ep["appid"], "window": f"{w['start']} to {w['end_inclusive']}",
        "slices": len(total), "pages": pages, "reviews_received": recv, "unique_reviews": len(ids),
        "steam_total_matching": sum(total.values()),
        "missing_vs_total_matching": short,
        "slices_with_gap": sum(1 for s in total if got[s] < total[s]),
        "negatives": neg, "positives": pos,
        "negatives_estimate_pre_pull": ep["english_negatives_estimate_2026_12_10"],
        "created_outside_window": outside, "first_page_utc": first, "last_page_utc": last,
    })

with open(a.out, "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0]))
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(f"{r['episode']:18s} uniq {r['unique_reviews']:>7,} neg {r['negatives']:>6,} (est {r['negatives_estimate_pre_pull']:>6,}) "
          f"pos {r['positives']:>7,} missing {r['missing_vs_total_matching']:>3} outside {r['created_outside_window']}")
print("total unique", sum(r["unique_reviews"] for r in rows), "neg", sum(r["negatives"] for r in rows),
      "est", sum(r["negatives_estimate_pre_pull"] for r in rows), "pos", sum(r["positives"] for r in rows),
      "missing", sum(r["missing_vs_total_matching"] for r in rows))
