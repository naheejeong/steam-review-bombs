"""Build the download plan for the Steam review-bomb download.

Run once:
    python make_manifest.py <steam-pilot dir> <output dir>

Writes manifest.json, manifest.md, manifest.sha256 and pilot_review_ids.txt.
manifest.json holds the episode windows, API parameters, pilot exclusion list and
the random seed for the 5,000-per-episode cap. pull_reviews.py checks it against
manifest.sha256.
"""
import datetime as dt, hashlib, json, os, secrets, sys

PILOT, OUT = sys.argv[1], sys.argv[2]
if os.path.exists(f"{OUT}/manifest.json"):
    sys.exit("manifest.json already exists and must not be regenerated.")

# 18 core episodes + 2 reserves. Windows are the primary rule (start: 3x baseline,
# end: 10% of peak) and the robustness rule (start: 5x baseline, end: 20% of peak),
# from steam-pilot/scan/windows_pf0.1.json and windows_pf0.2.json. Dates are
# inclusive UTC calendar days.
TYPES = {
    "hd2_psn": ("Helldivers 2, PSN account requirement", "company", "Policy, reversed in days"),
    "skyrim_mods": ("Skyrim, paid mods", "company", "Policy, reversed in days"),
    "gtav_openiv": ("GTA V, OpenIV takedown", "company", "Policy, reversed in days"),
    "apex_bp": ("Apex Legends, battle pass paywall", "company", "Policy, reversed in weeks"),
    "gowr_psn": ("God of War Ragnarok, PSN requirement", "company", "Policy, reversed in months"),
    "wt_economy": ("War Thunder, economy update", "company", "Policy, partly reversed"),
    "tww3_dlc": ("Total War: Warhammer III, DLC pricing", "company", "Policy, partly reversed"),
    "payday2_mtx": ("PAYDAY 2, paid stat-boosting items", "company", "Policy, reversed after a year"),
    "vrchat_eac": ("VRChat, anti-cheat ends client mods", "company", "Policy, not reversed"),
    "bluearchive_pity": ("Blue Archive, gacha pity change", "company", "Policy, not reversed"),
    "bl2_epic": ("Borderlands 2, sequel's Epic exclusivity", "company", "Company conduct"),
    "rl_epic": ("Rocket League, Epic acquires the studio", "company", "Company conduct"),
    "tf2_bots": ("Team Fortress 2, #FixTF2 protest", "company", "Company conduct"),
    "partyanimals_ai": ("Party Animals, studio AI-video contest", "company", "Company conduct"),
    "hd2_nerfs": ("Helldivers 2, weapon balance changes", "game", "Game change"),
    "poe2_02": ("Path of Exile 2, 0.2 balance update", "game", "Game change"),
    "ror2_sots": ("Risk of Rain 2, Seekers of the Storm update", "game", "Game change"),
    "hunt_1896": ("Hunt: Showdown 1896, engine update", "game", "Game change"),
    "dd2_mtx": ("Dragon's Dogma 2, launch MTX and performance", "reserve", "Reserve (mixed launch)"),
    "dbd_2026": ("Dead by Daylight, TheBurntPeanut DLC fallout", "reserve", "Reserve (company conduct)"),
}

sel = {e["id"]: e for e in json.load(open(f"{PILOT}/scan/episodes_selected.json"))}
prim = {r["id"]: r for r in json.load(open(f"{PILOT}/scan/windows_pf0.1.json"))}
rob = {r["id"]: r for r in json.load(open(f"{PILOT}/scan/windows_pf0.2.json"))}

def utc(d):
    return int(dt.datetime.fromisoformat(d).replace(tzinfo=dt.timezone.utc).timestamp())

episodes = []
for eid, (label, group, kind) in TYPES.items():
    s, e, n = prim[eid]["k3"]
    rs, re_, rn = rob[eid]["k5"]
    end_excl = (dt.date.fromisoformat(e) + dt.timedelta(days=1)).isoformat()
    episodes.append({
        "id": eid, "appid": int(sel[eid]["appid"]), "game": sel[eid]["name"], "label": label,
        "group": group, "type": kind, "trigger": sel[eid]["trigger"],
        "window_primary": {"start": s, "end_inclusive": e,
                           "date_range_start_unix": utc(s), "date_range_end_unix": utc(end_excl)},
        "window_robustness": {"start": rs, "end_inclusive": re_},
        "english_negatives_estimate_2026_12_10": n,
        "pull": group != "reserve",
    })

def ids(path, key=None):
    d = json.load(open(path))
    rows = d["reviews"] if key else d
    return [r["recommendationid"] for r in rows]

pilot_neg = sorted(set(ids(f"{PILOT}/data/sample.json", 1)) | set(ids(f"{PILOT}/data/sample2.json", 1)), key=int)
pilot_pos = sorted(set(ids(f"{PILOT}/data/hd2_pos_created_may4.json")) - set(pilot_neg), key=int)
with open(f"{OUT}/pilot_review_ids.txt", "w") as f:
    f.write("\n".join(pilot_neg + pilot_pos) + "\n")
ids_sha = hashlib.sha256(open(f"{OUT}/pilot_review_ids.txt", "rb").read()).hexdigest()

manifest = {
    "title": "Download plan: Steam review bombs and player churn",
    "planned_pull": {"start_utc": "2026-12-10", "finish_by_utc": "2026-12-11",
                     "note": "All episodes pulled within about one day so last_played is measured at nearly the same time."},
    "endpoint": "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/",
    "request_parameters": {
        "language": "english", "filter": 1, "review_type": 0, "purchase_type": 1,
        "filter_offtopic_activity": False, "num_per_page": 100, "cursor": "paged from '*'",
        "date_range": "timestamp_created within the primary window; window split into 1-day UTC slices, each slice paged to the end",
        "meaning": "English; every review created in the window, positive and negative (review_type 0 = all); all purchase types (purchase_type 1); off-topic reviews included (filter_offtopic_activity false)",
    },
    "pacing": "at least 1.2 s between requests; retry with backoff on errors and HTTP 429",
    "raw_storage": "gzip JSONL per episode, one line per API page, untouched response plus request parameters and pull time",
    "episodes": episodes,
    "pilot_exclusion": {
        "file": "pilot_review_ids.txt", "sha256": ids_sha,
        "n_pilot_reviews": len(pilot_neg),
        "n_extra_pilot_positives": len(pilot_pos),
        "rule": "The 5,117 pilot reviews (sample.json + sample2.json) are flagged and excluded from the confirmatory tests by recommendationid, then added back in a robustness check. The 100 extra Helldivers 2 positives (hd2_pos_created_may4.json) are listed for completeness; they are not in the negative population.",
    },
    "cap": {"per_episode": 5000, "method": "For each episode with more than 5,000 eligible reviews: eligible = negative at pull (voted_up false), duplicates and pilot IDs removed. Sort eligible recommendationids as integers and draw numpy.random.default_rng(seed + episode index in this list, from 0).choice(ids, 5000, replace=False). Episodes with 5,000 or fewer keep all.", "seed": secrets.randbelow(2**31)},
    "out_of_scope_for_pull": "No cleaning, deduplication, hashing of IDs, capping or labeling happens in the pull step. Those run later on copies of the raw files.",
}

blob = json.dumps(manifest, indent=2, ensure_ascii=False).encode()
open(f"{OUT}/manifest.json", "wb").write(blob)
h = hashlib.sha256(blob).hexdigest()
open(f"{OUT}/manifest.sha256", "w").write(f"{h}  manifest.json\n")

core = [e for e in episodes if e["pull"]]
lines = [f"# Download plan", "",
         f"Download: {manifest['planned_pull']['start_utc']} to {manifest['planned_pull']['finish_by_utc']} (UTC).", "",
         "## What gets pulled", "",
         "Valve's IUserReviewsService/GetAppReviews endpoint. English, every review created in the window (positive and negative), all purchase types, off-topic reviews included, 100 per page, cursor paging within 1-day UTC slices, at least 1.2 s between requests. Raw pages are saved untouched as gzip JSONL with the pull time of each page.", "",
         "## Episodes (18 core, 2 reserves not pulled)", "",
         "| # | Episode | App ID | Group | Primary window (UTC, inclusive) | Robustness window | English negatives (est.) |",
         "|---|---|---|---|---|---|---|"]
for i, e in enumerate(episodes, 1):
    w, r = e["window_primary"], e["window_robustness"]
    tag = "" if e["pull"] else " (reserve, not pulled)"
    lines.append(f"| {i} | {e['label']}{tag} | {e['appid']} | {e['group']} | {w['start']} to {w['end_inclusive']} | {r['start']} to {r['end_inclusive']} | {e['english_negatives_estimate_2026_12_10']:,} |")
lines += ["", f"Core total, English negatives estimated Dec 10, 2026: {sum(e['english_negatives_estimate_2026_12_10'] for e in core):,}.", "",
          "## Pilot exclusions", "",
          f"{len(pilot_neg):,} pilot review IDs (both pilots) plus {len(pilot_pos)} extra Helldivers 2 positives, in pilot_review_ids.txt (SHA-256 `{ids_sha}`). Flagged and excluded from the confirmatory tests, added back in a robustness check.", "",
          "## Cap", "",
          f"5,000 reviews per episode, simple random sample, seed **{manifest['cap']['seed']}**, applied after exclusions in the cleaning step.", "",
          "## Not done in the pull", "",
          manifest["out_of_scope_for_pull"], ""]
open(f"{OUT}/manifest.md", "w").write("\n".join(lines))
print(h)
