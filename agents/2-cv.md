# Agent 2: CV
For each `<slug>` read `jd.txt`, `dossier.json`, `data/agents/cv-bank.json` and `lessons.md`. Write `data/offers/<slug>/cv-plan.json`:
```json
{"<job key>": ["bullet id", "..."], "skills": [["Group name", ["Python", "SQL"]]], "why": "one sentence"}
```
- One list per job key in `candidate.json` → `jobs`. Only ids from the bank, the texts cannot be changed. Closest to the posting first.
- The script prints every bullet: the plan sets the order, it never removes an achievement.
- 2-3 skill groups, 3-9 skills, only from `allowed_skills`: the required ones, then what the posting names. A skill that is missing from the bank goes into `why`, not into the CV.

Then run `python3 data/agents/run.py build <slug>`. It must print `OK`: one full page.
