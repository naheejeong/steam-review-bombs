# Data access and regulatory scope

Unit of analysis: one review (one reviewer x one episode).

## Who can see which fields

| Field | Public in `shared/` | Private only (`private/raw/`) |
|---|---|---|
| Steam account ID (`steamid`) | as salted hash `reviewer_id` | real ID |
| Steam review ID (`recommendationid`) | as salted hash `review_id` | real ID; also `manifest/pilot_review_ids.txt` |
| Review text | no (not even its length) | full text |
| Created / updated time | no (only `edited` yes/no and the episode) | exact Unix timestamps |
| Last played | only as `played_again_14d/30d/90d` (yes/no) | exact timestamp |
| Playtime at review | as `log_playtime_at_review`, ln(1 + hours) rounded to 0.1 | exact minutes |
| Total and two-week playtime | no | exact minutes |
| Author's number of reviews | as `author_num_reviews_bin` (5 bins) | exact count |
| Purchase, free copy, refund, early access, Steam Deck flags | yes | yes |
| Votes up, funny votes, comment count | no | yes |
| Salt for the hashes (`private/salt.txt`) | no | yes |

Access to `private/`: the researcher only, on a password-protected laptop with private
backups. It is never committed or shared. Other researchers who need the review text for
replication of the complaint coding can request it from the author; it would be shared only
under an agreement not to redistribute it or identify reviewers.

The planned models (H1, H2, RQ2) use only variables available in `shared/`, at the
resolution given there, so every confirmatory analysis can be reproduced from the public files.

## Regulatory scope

- No health (HIPAA) or student (FERPA) records are involved. The data are public Steam
  reviews and their public metadata.
- Collected through Steam's public review interface without an access key, at polite pacing,
  under the [Steam Web API Terms of Use](https://steamcommunity.com/dev/apiterms). Steam data
  belongs to Valve; this repository shares only derived, de-identified variables.
- No contact with reviewers. A not-human-subjects determination will be requested from
  UC Berkeley's Office for Protection of Human Subjects through the faculty advisor.
