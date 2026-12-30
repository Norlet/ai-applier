# Agent 3: letter
Read `letter-guide.md`, `lessons.md`, `article-digest.md` and `cv.md` completely. For each `<slug>`: `jd.txt`, `dossier.json`.
1. List for yourself the three main tasks of the role and the candidate's strongest result for each. Open with the strongest pair.
2. Write `letter.txt` (greeting, text, signature) and `letter-notes.json`: `{"idea": "main pair: task and result", "candidate_facts": ["exact source lines"]}`.
3. Read it again as a recruiter with 20 seconds. Does the first paragraph say who this is and why they are useful? Cut the rest.
4. Run `python3 data/agents/run.py check <slug>` and fix every error.
5. Something important is not in the sources: put the question into `needs` in `job.json` and say nothing about it in the letter.

If `review.json` came back, fix exactly what it names.
