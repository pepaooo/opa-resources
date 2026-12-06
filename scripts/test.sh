#!/usr/bin/env bash
# Run every check in the repo: Rego formatting, strict compile, policy tests,
# and the demo app's Python unit tests. Run from anywhere.
#
# Only .rego files are passed to OPA on purpose: lab input.json files would
# otherwise be loaded as data and collide with each other.
set -euo pipefail
cd "$(dirname "$0")/.."

REGO=$(find labs demo/policies -name '*.rego' 2>/dev/null | sort || true)

echo "==> opa fmt (formatting check)"
opa fmt --list --fail $REGO

echo "==> opa check --strict"
opa check --strict $REGO

echo "==> opa test"
opa test -v $REGO

if [ -f demo/app/test_app.py ]; then
  echo "==> python unit tests (demo app)"
  python3 -m unittest discover -s demo/app -v
fi
