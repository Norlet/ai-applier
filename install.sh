#!/usr/bin/env bash
# Usage: ./install.sh [FOLDER], default ./workspace. Puts career-ops there and adds the agent network to it. Never overwrites your own files.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
W="${1:-$SRC/workspace}"
TAG="${CAREER_OPS_TAG:-career-ops-v2.0.0}"
for c in git node npm python3; do command -v "$c" >/dev/null || { echo "Please install $c first"; exit 1; }; done
[ -d "$W" ] || git -c advice.detachedHead=false clone --quiet --depth 1 --branch "$TAG" https://github.com/career-ops-hq/career-ops.git "$W"
cd "$W"
[ -f generate-pdf.mjs ] || { echo "$W exists but is not an AI Applier folder. Choose another one"; exit 1; }
npm install --silent
npx playwright install chromium
mkdir -p data/agents data/offers data/forms data/templates data/cache output
cp "$SRC"/agents/{run.py,table.py,apply_fixes.py,README.md,letter-guide.md} "$SRC"/agents/[1-5]-*.md data/agents/
cp "$SRC"/sources/*.py "$SRC"/sources/*.yml data/
cp "$SRC"/forms/*.mjs data/forms/
cp -n "$SRC"/templates/* data/templates/ || true
# yours after the first install: never replaced
for f in candidate.json cv-bank.json cv-base.json; do [ -e "data/agents/$f" ] || cp "$SRC/example/$f" data/agents/; done
[ -e data/agents/lessons.md ] || cp "$SRC/agents/lessons.md" data/agents/
grep -q 'data/agents/README.md' modes/_custom.md 2>/dev/null || cat >> modes/_custom.md <<'T'

## Agent network
- "Run a round of N": read `data/agents/README.md` and follow it. Nothing is submitted without the candidate's approval.
T
python3 data/agents/run.py status
echo "Ready. Now open $W in Claude Code or Codex and say: set up my profile"
