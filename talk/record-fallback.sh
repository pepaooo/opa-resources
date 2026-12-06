#!/usr/bin/env bash
# Run every demo command from talk/demo-script.md and save the output to
# talk/recorded/, so there's something to show if a live demo fails.
# The compose demos are recorded only if the stack is running
# (cd demo && docker compose up -d --build).
#
# Each command is given literally on stdin (quoted heredoc), exactly as typed
# on stage, so no extra escaping is needed.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=talk/recorded
mkdir -p "$OUT"

run() { # name; command text on stdin
  local file="$OUT/$1.txt" cmd
  cmd=$(cat)
  { printf '$ %s\n\n' "$cmd"; bash -c "$cmd" 2>&1 || true; } > "$file"
  echo "recorded $file"
}

run 01-rego-basics <<'CMD'
opa eval -f pretty -d labs/lib -d labs/01-rego-basics/policy.rego 'data.lab01.basics'
CMD
run 04-jwt-decode <<'CMD'
opa eval -f pretty -d labs/lib 'io.jwt.decode(data.tokens.mint(data.fixtures.okta_claims("carol")))[1]'
CMD
run 04-jwt-allow <<'CMD'
opa eval -f raw -d labs/lib -d labs/04-jwt-claims/policy.rego \
  'data.lab04.jwt.allow with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "action": "invoices:read"}'
CMD
run 05-two-tokens <<'CMD'
opa eval -f pretty -d labs/lib '[data.fixtures.okta_claims("bob"), data.fixtures.netiq_claims("bob")]'
CMD
run 05-same-decision <<'CMD'
for p in okta netiq; do
  opa eval -f raw -d labs/lib -d labs/05-vendor-neutral/policy.rego \
    "data.lab05.neutral.allow with input as {\"token\": data.tokens.mint(data.fixtures.${p}_claims(\"bob\")), \"action\": \"payments:approve\"}"
done
CMD
run 06-self-approval <<'CMD'
opa eval -f pretty -d labs/lib -d labs/06-separation-of-duties/policy.rego \
  'data.lab06.sod.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("frank")), "request": {"id": "PAY-1001", "created_by": "frank", "amount": 5000}}'
CMD
run 06-toxic-report <<'CMD'
opa eval -f pretty -d labs/lib -d labs/06-separation-of-duties/policy.rego 'data.lab06.sod.toxic_assignments'
CMD
run 07-confused-deputy <<'CMD'
opa eval -f pretty -d labs/lib -d labs/07-ai-agent-tools/policy.rego \
  'data.lab07.agents.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("dave")), "agent_id": "support-copilot", "tool": "crm.get_customer"}'
CMD
run 07-approved-transfer <<'CMD'
opa eval -f pretty -d labs/lib -d labs/07-ai-agent-tools/policy.rego \
  'data.lab07.agents.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "agent_id": "finance-agent", "tool": "payments.create_transfer", "approval": {"approved_by": "bob"}}'
CMD
run 08-rag-filter <<'CMD'
opa eval -f pretty -d labs/lib -d labs/08-rag-filtering/policy.rego \
  'data.lab08.rag.allowed_ids with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "documents": [{"id": "d1", "department": "engineering", "classification": "public"}, {"id": "d3", "department": "finance", "classification": "confidential"}, {"id": "d4", "department": "security", "classification": "restricted", "acl_groups": ["iam-admin"]}]}'
CMD
run 08-partial-eval <<'CMD'
opa eval --partial --unknowns input.document -d labs/lib -d labs/08-rag-filtering/policy.rego -f source \
  'data.lab08.rag.allowed(input.document, data.identity.normalize(data.fixtures.okta_claims("carol")))'
CMD
run 10-tests <<'CMD'
scripts/test.sh 2>&1 | grep -E '^(==>|PASS:|FAIL:|OK|Ran)'
CMD

if curl -fs http://localhost:8080/healthz >/dev/null 2>&1; then
  run 09-compose-smoke <<'CMD'
demo/smoke.sh
CMD
  run 09-compose-deputy <<'CMD'
curl -s -X POST -H "Authorization: Bearer $(cat demo/tokens/okta-dave.jwt)" -H "X-Agent-Id: support-copilot" \
  localhost:8080/agent/tools/crm.get_customer
CMD
  run 09-decision-log <<'CMD'
cd demo && docker compose logs --no-log-prefix opa | grep decision_id | tail -1
CMD
else
  echo "demo stack not running: skipped compose recordings"
fi
