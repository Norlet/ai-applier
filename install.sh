#!/usr/bin/env bash
# Puts career-ops into ./workspace and adds the agent network to it. Never overwrites your own files.
set -euo pipefail
cd "$(dirname "$0")"
TAG="${CAREER_OPS_TAG:-career-ops-v2.0.0}"
for c in git node npm python3; do command -v "$c" >/dev/null || { echo "Please install $c first"; exit 1; }; done
[ -d workspace ] || git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$TAG" https://github.com/career-ops-hq/career-ops.git workspace
cd workspace
npm install --silent
npx playwright install chromium
mkdir -p data/agents data/offers data/forms data/templates data/cache output
cp ../agents/run.py ../agents/apply_fixes.py ../agents/[1-5]-*.md ../agents/README.md ../agents/letter-guide.md data/agents/
cp ../sources/*.py ../sources/*.yml data/
cp ../forms/*.mjs data/forms/
cp -n ../templates/* data/templates/ || true
# yours after the first install: never replaced
for f in candidate.json cv-bank.json cv-base.json; do [ -e "data/agents/$f" ] || cp "../example/$f" data/agents/; done
[ -e data/agents/lessons.md ] || cp ../agents/lessons.md data/agents/
grep -q 'data/agents/README.md' modes/_custom.md 2>/dev/null || cat >> modes/_custom.md <<'T'

## Agent network
- "Run a round of N": read `data/agents/README.md` and follow it. Nothing is submitted without the candidate's approval.
T
python3 data/agents/run.py status
echo "Ready. Now open the workspace folder in Claude Code and say: set up my profile"
