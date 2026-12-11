"""Pull every English review created in each frozen episode window from Steam.

Usage:
    python pull_reviews.py --manifest ../manifest/manifest.json --out ../private/raw [--max-minutes 9] [--only ID ...]

What it does
- Verifies manifest.json against manifest.sha256 and refuses to run if it changed.
- For each core episode (pull = true), splits the primary window into 1-day UTC
  slices. If a day holds more than SPLIT_AT reviews (count probe, num_per_page=1),
  that day is split into 1-hour slices so no cursor chain gets too deep.
- Pages each slice with Valve's cursor (100 per page) until an empty page or a
  repeated cursor.
- Writes one JSON line per page to raw/<episode>.jsonl.gz: the untouched API
  response plus the request parameters, slice, page number and UTC pull time.
- Saves progress after every page in raw/_state/<episode>.json, so the script can
  be stopped at any time and re-run to resume where it left off.
- Logs each slice's total_matching against the number of reviews received in
  raw/_logs/slices.csv; a mismatch is a gap to report.

Nothing here cleans, deduplicates, hashes or filters reviews. That is a later step
that works on copies of these files.
"""
import argparse, csv, datetime as dt, gzip, hashlib, json, os, sys, time
import urllib.error, urllib.parse, urllib.request

API = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"
PAUSE = 1.2          # seconds between requests
SPLIT_AT = 5000      # reviews per day above which a day is pulled in 1-hour slices
UA = "academic-research-review-pull/1.0"

last_call = [0.0]


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def call(params):
    """One API request with polite pacing and retries. Returns (status, parsed body)."""
    url = API + "?" + urllib.parse.urlencode({"input_json": json.dumps(params)})
    for attempt in range(8):
        wait = PAUSE - (time.time() - last_call[0])
        if wait > 0:
            time.sleep(wait)
        last_call[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = json.load(r)
                if "response" not in body:
                    raise ValueError("no 'response' key")
                return r.status, body
        except urllib.error.HTTPError as e:
            delay = 30 * (attempt + 1) if e.code == 429 else 5 * (attempt + 1)
            print(f"  HTTP {e.code}, retry in {delay}s", flush=True)
            time.sleep(delay)
        except Exception as e:  # timeouts, resets, bad JSON
            delay = 5 * (attempt + 1)
            print(f"  {type(e).__name__}: {e}, retry in {delay}s", flush=True)
            time.sleep(delay)
    raise RuntimeError("giving up after 8 attempts")


def base_params(ep, start, end):
    return {"appid": ep["appid"], "language": "english", "filter": 1, "review_type": 0,
            "purchase_type": 1, "filter_offtopic_activity": False,
            "date_range_start": start, "date_range_end": end}


def plan_slices(ep, log):
    """1-day slices over the window; days above SPLIT_AT are split into hours."""
    w = ep["window_primary"]
    slices, t = [], w["date_range_start_unix"]
    while t < w["date_range_end_unix"]:
        day_end = t + 86400
        _, body = call(dict(base_params(ep, t, day_end), num_per_page=1, cursor="*"))
        n = body["response"].get("total_matching", 0)
        log.writerow([now(), ep["id"], "probe_day", t, day_end, n, "", ""])
        if n > SPLIT_AT:
            slices += [[h, h + 3600] for h in range(t, day_end, 3600)]
        else:
            slices.append([t, day_end])
        t = day_end
    return slices


def pull_episode(ep, out, log, deadline):
    os.makedirs(f"{out}/_state", exist_ok=True)
    state_path = f"{out}/_state/{ep['id']}.json"
    st = json.load(open(state_path)) if os.path.exists(state_path) else {}
    if st.get("done"):
        return True
    if "slices" not in st:
        st = {"slices": plan_slices(ep, log), "i": 0, "cursor": "*", "page": 0, "got": 0,
              "total": None, "started_at": now()}
        json.dump(st, open(state_path, "w"))
    raw = gzip.open(f"{out}/{ep['id']}.jsonl.gz", "at", encoding="utf-8")
    try:
        while st["i"] < len(st["slices"]):
            if time.time() > deadline:
                return False
            s, e = st["slices"][st["i"]]
            params = dict(base_params(ep, s, e), num_per_page=100, cursor=st["cursor"])
            status, body = call(params)
            resp = body["response"]
            reviews = resp.get("reviews", [])
            if st["page"] == 0:
                st["total"] = resp.get("total_matching")
            raw.write(json.dumps({"episode": ep["id"], "appid": ep["appid"], "slice": [s, e],
                                  "page": st["page"], "pulled_at_utc": now(), "http_status": status,
                                  "request": params, "body": body}, ensure_ascii=False) + "\n")
            raw.flush()
            st["got"] += len(reviews)
            st["page"] += 1
            nxt = resp.get("cursor")
            if not reviews or not nxt or nxt == st["cursor"]:
                log.writerow([now(), ep["id"], "slice", s, e, st["total"], st["got"], st["page"]])
                st.update(i=st["i"] + 1, cursor="*", page=0, got=0, total=None)
            else:
                st["cursor"] = nxt
            json.dump(st, open(state_path, "w"))
        st["done"], st["finished_at"] = True, now()
        json.dump(st, open(state_path, "w"))
        return True
    finally:
        raw.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-minutes", type=float, default=1e9)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()

    mdir = os.path.dirname(os.path.abspath(a.manifest))
    want = open(f"{mdir}/manifest.sha256").read().split()[0]
    got = hashlib.sha256(open(a.manifest, "rb").read()).hexdigest()
    if want != got:
        sys.exit(f"manifest.json hash {got} does not match frozen hash {want}")
    man = json.load(open(a.manifest))

    os.makedirs(f"{a.out}/_logs", exist_ok=True)
    logf = open(f"{a.out}/_logs/slices.csv", "a", newline="")
    log = csv.writer(logf)
    if logf.tell() == 0:
        log.writerow(["logged_at_utc", "episode", "kind", "slice_start", "slice_end",
                      "total_matching", "received", "pages"])
    deadline = time.time() + a.max_minutes * 60
    eps = [e for e in man["episodes"] if e["pull"] and (not a.only or e["id"] in a.only)]
    for ep in eps:
        print(f"{now()} {ep['id']}", flush=True)
        done = pull_episode(ep, a.out, log, deadline)
        logf.flush()
        if not done:
            print("time limit reached; re-run to resume", flush=True)
            return 3
    print(f"{now()} all episodes done", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
