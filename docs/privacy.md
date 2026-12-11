# How reviewer identities are protected

## Steam IDs are replaced by salted hashes

Every Steam account has a public 64-bit ID (`steamid`, e.g. 7656119xxxxxxxxxx) that opens the
person's profile at `steamcommunity.com/profiles/<steamid>`. In `shared/`, it is replaced by

    reviewer_id = first 16 hex characters of HMAC-SHA256(salt, steamid)

**Why a salt (secret key) is needed.** Steam IDs are not random: they all start at
76561197960265728 and run through only about two billion accounts. A plain SHA-256 of a
Steam ID can be reversed by hashing every possible ID, which takes minutes on a laptop.
With a secret salt, that is impossible without the salt. The salt lives only in
`private/salt.txt`, is never committed, and is the same for all episodes, so a reviewer who
appears in two games gets the same `reviewer_id` in both.

## What else could identify a reviewer

A public Steam review page shows the review text, the posting and update dates, "hours at
review time", "hours on record" and the author's number of reviews. Any of these, given
exactly with the game, can pick out a single review and so its author. In an earlier
version of `shared/`, game + date + hours at review + total hours was unique for 90% of
rows. Therefore `shared/` gives:

- No review text, and not its length.
- No dates or times. Episode, and whether the review falls inside the stricter robustness
  window, are the only time information.
- No total or recent playtime. Playtime at review only as log(1 + hours), rounded to 0.1,
  which is the scale the models use.
- The author's review count only in five bins (1, 2-5, 6-20, 21-100, 101+).
- Outcomes (played again after 14, 30, 90 days) as yes/no only.
- Salted hashes in place of Steam account IDs and review IDs.

On the fields a review page reveals, about 2% of rows are unique, and those cannot be
matched to a page without a date or exact hours. The list of pilot review IDs
(`manifest/pilot_review_ids.txt`) stays private; its hash is in `manifest.json`.

`code/check_shareable.py` fails if a real ID, a piece of review text, or an exact
page-visible column appears in `shared/`, or if more than 5% of rows are unique on the
page-visible fields. Run it before every commit.
