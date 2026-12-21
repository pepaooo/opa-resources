#!/usr/bin/env bash
# Build the talk deck (60 and 90 minutes), test it and check the output.
# Needs python3 and opa (1.23.0) on PATH. Run from anywhere.
set -euo pipefail
cd "$(dirname "$0")/../.."

VENV=talk/slides/.venv
if [ ! -x "$VENV/bin/python" ]; then
  python3 -m venv "$VENV"
fi
"$VENV/bin/pip" install -q -r talk/slides/requirements.txt

echo "==> slide unit tests"
mkdir -p talk/slides/out
if ! "$VENV/bin/python" -m unittest discover -s talk/slides/tests -t . > talk/slides/out/tests.log 2>&1; then
  cat talk/slides/out/tests.log
  exit 1
fi
grep -E "^(Ran|OK)" talk/slides/out/tests.log

for length in 60 90; do
  echo "==> build --length $length"
  "$VENV/bin/python" talk/slides/build.py --length "$length"
  "$VENV/bin/python" -m talk.slides.check "talk/slides/out/opa-talk-$length.pptx" --length "$length"
done

# Spanish deck on the company template (reference/ is not in git: skipped if absent).
if [ -f "reference/20260312 TemplateoptimaLatam.pptx" ]; then
  echo "==> build --lang es"
  "$VENV/bin/python" talk/slides/build.py --lang es
  "$VENV/bin/python" -m talk.slides.check talk/slides/out/opa-talk-60-es.pptx --lang es
else
  echo "==> skip --lang es: company template not found in reference/"
fi
