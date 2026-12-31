# AI Applier

A small network of AI agents that finds internships and junior jobs, tailors your CV, writes a short cover letter for each posting and checks its own work. **You press "Submit", never the agents.**

It runs in [Claude Code](https://claude.com/claude-code) or Codex on top of the open-source project [career-ops](https://github.com/career-ops-hq/career-ops).

```mermaid
flowchart LR
  A[Job sources] --> B[Script: one list, no duplicates]
  B --> C[Script: fit score 0-100]
  C --> D[Agent 1: researcher]
  D --> E[Agent 2: CV]
  E --> F[Agent 3: letter]
  F --> G[Script: automatic check]
  G --> H[Agent 4: reviewer]
  H -->|rework| F
  H -->|pass| I[You approve and submit]
  H --> J[Agent 5: improver]
  J -->|new rules| F
```

## What it does

- **Finds jobs.** Scans employer career pages plus two Austrian job boards, then merges duplicates.
- **Ranks them.** Every posting gets a score with reasons, for example `77 +Python +SQL +risk and banking -fluent German`. The score sets the order; it does not hide anything.
- **Tailors the CV.** Agents choose the order of bullets you have approved. They cannot rewrite or invent them. The result is one A4 page.
- **Writes the letter.** 110 to 200 words, strongest result first, in English or German.
- **Checks itself.** A script looks for numbers without a source, cliches, copied sentences, the wrong language and more. A second agent then reviews the letter.
- **Learns.** Repeated mistakes become short rules in `lessons.md`.

## Install

You need Git, Python 3.9+, Node.js 22.19+ and Claude Code or Codex. On Windows type `python` where this page says `python3`.

<details><summary><b>Windows: install these programs first</b></summary>

In PowerShell, one line at a time:

```powershell
winget install Git.Git
winget install OpenJS.NodeJS.LTS
winget install Python.Python.3.12
```

Close PowerShell and open it again. For Codex: `npm install -g @openai/codex`.
If Windows says that running scripts is disabled, type `npm.cmd` and `codex.cmd` instead of `npm` and `codex`.
</details>

<details><summary><b>Mac: install these programs first</b></summary>

In Terminal, for Git and Python:

```bash
xcode-select --install
```

Get Node.js (LTS, `.pkg`) from [nodejs.org](https://nodejs.org), then open a new Terminal. For Codex: `npm install -g @openai/codex` (with `sudo` in front if it says `EACCES`).
</details>

**As a Claude Code plugin** (type inside Claude Code):

```
/plugin marketplace add Norlet/ai-applier
/plugin install ai-applier@ai-applier
```

**As a Codex plugin** (in a terminal):

```bash
codex plugin marketplace add Norlet/ai-applier
codex plugin add ai-applier@ai-applier
```

Then start a new chat and say **set up my job search**. The plugin asks before it installs anything and keeps your files in `~/ai-applier`.

**Without a plugin:**

```bash
git clone https://github.com/Norlet/ai-applier.git
cd ai-applier
python3 install.py
```

See a CV and letter for a fictional person (macOS, Linux or Git Bash):

```bash
./example/demo.sh
```

## Use it for yourself

1. Open the `workspace` folder (with the plugin: `~/ai-applier`) in Claude Code or Codex and say: **set up my profile**. Give it your CV.
2. Say: **fill data/agents/candidate.json, cv-bank.json and cv-base.json from my CV and show me every bullet**. Correct anything that is not true.
3. Say: **run a round of 5**.
4. In `candidate.json` set `only_places` (where you can work; `[]` means everywhere) and `skip_companies`.
5. Read `data/batch-ready.md`, open the PDFs, then apply on the employer's site.

The scripts also work alone:

```bash
cd workspace
python3 data/agents/run.py scan      # read all sources, can take an hour the first time
python3 data/agents/run.py next 5    # take the 5 best new postings
python3 data/agents/run.py status    # what is ready, what needs you
python3 data/agents/run.py quick FILE   # CVs for a JSON list of postings, no AI needed
python3 data/agents/table.py         # Excel table with statuses and company tiers (needs openpyxl)
```

## Files

| Folder | What is inside |
|---|---|
| `agents/` | The five agent prompts, the letter guide, the lessons and `run.py`, which runs everything |
| `sources/` | Job board reader, ranking and search filters |
| `forms/` | Letter to PDF, and a visible browser window for filling in forms |
| `templates/` | One-page CV template |
| `example/` | A fictional person for the demo |
| `skills/`, `.claude-plugin/`, `.codex-plugin/`, `.agents/` | The plugin for Claude Code and Codex |
| `tests/` | Offline self-check: `python3 tests/test_run.py` |

## Privacy and fair use

- Your CV and letters are kept in `workspace/`, which Git ignores. The AI you use reads them to do its work, so they are sent to Anthropic or OpenAI under your own account. With the plugin they are in `~/ai-applier`.
- Agents do not create accounts, enter passwords or solve captchas, and they do not submit forms.
- Follow the rules of each job site. A few good applications work better than hundreds of weak ones.

## Limits

- Search filters are set for Austria and remote work. Change `workspace/data/rank.py` and the `portals-*.yml` files for another country.
- Letters are checked in English and German only.
- The fit score is a set of text rules, not a prediction of your chances.

## Credits

Built by [Maxim Rogovoy](https://github.com/Norlet). Scanning, PDF building and tracking come from [career-ops](https://github.com/career-ops-hq/career-ops) by Santiago Fernández de Valderrama (MIT). The installer downloads it; its code is not copied here.

MIT License.
