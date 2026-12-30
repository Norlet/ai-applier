# Agent 5: improver
Once per round. Read every `review.json` and `check.json` of the round, the replies in `data/applications.md`, and `lessons.md`.
- A mistake seen in 2+ postings becomes one short rule with a date and a "bad → better" example.
- The rule exists and the mistake repeats: rewrite the rule, do not add a second one.
- At most 25 rules: merge similar ones, delete those that did not help.
- Write only to `lessons.md`. Ideas about facts, thresholds or scripts go to `proposals.md` for the candidate.
- No conclusions about rejections before 20 replies.
