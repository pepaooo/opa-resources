#!/usr/bin/env bash
# Mint the simulated demo tokens into demo/tokens/<provider>-<user>.jwt.
# Signed with the TEST-ONLY key in labs/lib/tokens.rego; they expire in 2100.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p demo/tokens
for p in okta netiq; do
  for u in alice bob carol dave erin frank; do
    opa eval -f raw -d labs/lib "data.tokens.mint(data.fixtures.${p}_claims(\"$u\"))" > "demo/tokens/$p-$u.jwt"
  done
done
echo "minted $(ls demo/tokens | wc -l | tr -d ' ') tokens into demo/tokens/"
