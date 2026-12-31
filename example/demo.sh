#!/usr/bin/env bash
# Builds and checks one CV and letter for a fictional person in a throwaway folder. Run python3 install.py first.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d workspace ] || { echo "Run python3 install.py first"; exit 1; }
D="$(mktemp -d)"; trap 'rm -rf "$D"' EXIT
cp -R workspace/. "$D/"
cp example/cv.md "$D/cv.md"; : > "$D/article-digest.md"; cp example/*.json "$D/data/agents/"
S=Sample-Bank-Working-Student-Risk-Data; mkdir -p "$D/data/offers/$S" demo-output; cp example/offer/* "$D/data/offers/$S/"
(cd "$D" && python3 data/agents/run.py build $S && python3 data/agents/run.py check $S && python3 data/agents/run.py fit $S)
cp "$D"/output/*"$S".pdf demo-output/; echo "See demo-output/"
