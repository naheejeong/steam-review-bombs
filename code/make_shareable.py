"""Build the de-identified, shareable dataset from the raw pull.

Usage:
    python make_shareable.py --manifest ../manifest/manifest.json --raw ../private/raw \
        --salt ../private/salt.txt --out ../shared

Reads private/raw/ (never changes it) and writes:
    shared/reviews.csv.gz   one row per unique review, all 18 episodes, positive and negative
    shared/sample_flow.csv  counts at each step, per episode (the sample-flow figure)

De-identification (see docs/privacy.md):
- Steam account IDs and review IDs are replaced by salted hashes
  (first 16 hex characters of HMAC-SHA256(salt, id)). The salt stays in private/.
- Nothing that appears on a public Steam review page is given exactly, so rows cannot be
  matched back to a review: no review text or length, no dates or times, no total or
  recent playtime, playtime at review only as log(1 + hours) rounded to 0.1, and the
  author's review count only in bins. Outcomes are given as yes/no only.

Cleaning steps, in order (counts logged in sample_flow.csv):
1. Pages read, reviews received.
2. Duplicate review IDs dropped (pages can overlap while Steam's data changes).
3. Pilot reviews flagged (pilot_review = 1); never deleted.
4. 5,000-per-episode cap, exactly as set in the manifest: eligible = negative and
   not a pilot review; ids sorted as integers; numpy.random.default_rng(seed + episode
   index in the manifest list, from 0).choice(ids, 5000, replace=False) when an episode
   has more than 5,000 eligible reviews; otherwise all eligible reviews are in the sample.
   Flagged as in_capped_sample = 1.
5. Edited reviews and missing playtime at review are flagged, not dropped, so each
   analysis can apply the exclusion rules in manifest/analysis_plan.md.
"""
import argparse, csv, datetime as dt, gzip, hashlib, hmac, json, os
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--manifest", required=True)
ap.add_argument("--raw", required=True)
ap.add_argument("--salt", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

man = json.load(open(a.manifest))
salt = open(a.salt).read().strip().encode()
mdir = os.path.dirname(os.path.abspath(a.manifest))
pilot = set(open(os.path.join(mdir, man["pilot_exclusion"]["file"])).read().split())
seed = man["cap"]["seed"]
CAP = man["cap"]["per_episode"]
DAY = 86400


def h(x):
    return hmac.new(salt, str(x).encode(), hashlib.sha256).hexdigest()[:16]


COLS = ["review_id", "reviewer_id", "episode", "episode_group", "appid", "game",
        "voted_up", "edited", "churn_14d", "churn_30d", "churn_90d",
        "log_playtime_at_review", "playtime_at_review_missing", "author_num_reviews_bin",
        "steam_purchase", "received_for_free", "refunded",
        "written_during_early_access", "primarily_steam_deck",
        "in_robustness_window", "pilot_review", "in_capped_sample"]


def nrev_bin(n):
    if n is None:
        return None
    for hi, label in ((1, "1"), (5, "2-5"), (20, "6-20"), (100, "21-100")):
        if n <= hi:
            return label
    return "101+"


def log_hours(minutes):
    return None if minutes is None else round(float(np.log1p(minutes / 60)), 1)

os.makedirs(a.out, exist_ok=True)
flow = []
out = gzip.open(f"{a.out}/reviews.csv.gz", "wt", newline="", encoding="utf-8")
w = csv.DictWriter(out, fieldnames=COLS)
w.writeheader()

for idx, ep in enumerate(man["episodes"]):
    if not ep["pull"]:
        continue
    pages = received = 0
    reviews = {}   # recommendationid -> (review, pull time of its page)
    for line in gzip.open(f"{a.raw}/{ep['id']}.jsonl.gz", "rt", encoding="utf-8"):
        d = json.loads(line)
        pages += 1
        pulled = int(dt.datetime.fromisoformat(d["pulled_at_utc"]).timestamp())
        for r in d["body"]["response"].get("reviews", []):
            received += 1
            reviews.setdefault(r["recommendationid"], (r, pulled))

    neg = [rid for rid, (r, _) in reviews.items() if not r["voted_up"]]
    pil = [rid for rid in neg if rid in pilot]
    eligible = sorted((rid for rid in neg if rid not in pilot), key=int)
    if len(eligible) > CAP:
        rng = np.random.default_rng(seed + idx)
        sample = set(rng.choice(np.array(eligible, dtype=object), CAP, replace=False))
    else:
        sample = set(eligible)

    rob = ep["window_robustness"]
    rob_s = int(dt.datetime.fromisoformat(rob["start"]).replace(tzinfo=dt.timezone.utc).timestamp())
    rob_e = int(dt.datetime.fromisoformat(rob["end_inclusive"]).replace(tzinfo=dt.timezone.utc).timestamp()) + DAY

    n_edited = n_missing = 0
    for rid in sorted(reviews, key=int):
        r, pulled = reviews[rid]
        au = r["author"]
        c, u = r["timestamp_created"], r["timestamp_updated"]
        lp = au.get("last_played")
        par = au.get("playtime_at_review")
        churn = lambda k: None if lp is None else int(lp < c + k * DAY)  # 1 = no play from k days after the review onward
        edited = int(u != c)
        if not r["voted_up"]:
            n_edited += edited
            n_missing += par is None
        w.writerow({
            "review_id": h(rid), "reviewer_id": h(au["steamid"]),
            "episode": ep["id"], "episode_group": ep["group"], "appid": ep["appid"], "game": ep["game"],
            "voted_up": int(r["voted_up"]), "edited": edited,
            "churn_14d": churn(14), "churn_30d": churn(30), "churn_90d": churn(90),
            "log_playtime_at_review": log_hours(par), "playtime_at_review_missing": int(par is None),
            "author_num_reviews_bin": nrev_bin(au.get("num_reviews")),
            "steam_purchase": int(bool(r.get("steam_purchase"))), "received_for_free": int(bool(r.get("received_for_free"))),
            "refunded": int(bool(r.get("refunded"))), "written_during_early_access": int(bool(r.get("written_during_early_access"))),
            "primarily_steam_deck": int(bool(r.get("primarily_steam_deck"))),
            "in_robustness_window": int(rob_s <= c < rob_e),
            "pilot_review": int(rid in pilot), "in_capped_sample": int(rid in sample),
        })
    flow.append({"episode": ep["id"], "pages": pages, "reviews_received": received,
                 "duplicates_dropped": received - len(reviews), "unique_reviews": len(reviews),
                 "positive": len(reviews) - len(neg), "negative": len(neg),
                 "negative_pilot_set_aside": len(pil), "negative_eligible_for_cap": len(eligible),
                 "capped_sample": len(sample),
                 "capped_sample_edited": sum(reviews[x][0]["timestamp_updated"] != reviews[x][0]["timestamp_created"] for x in sample),
                 "capped_sample_unedited": sum(reviews[x][0]["timestamp_updated"] == reviews[x][0]["timestamp_created"] for x in sample),
                 "negative_edited": n_edited, "negative_missing_playtime_at_review": n_missing})
    print(flow[-1], flush=True)
out.close()

tot = {k: sum(f[k] for f in flow) for k in flow[0] if k != "episode"}
tot["episode"] = "TOTAL"
with open(f"{a.out}/sample_flow.csv", "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=list(flow[0]))
    wr.writeheader()
    wr.writerows(flow + [tot])
print(tot)
