#!/usr/bin/env bash
# Smoke test for the running demo: every request below must return the
# expected HTTP status. Run after `docker compose up -d --build`.
set -euo pipefail
cd "$(dirname "$0")"
APP=${APP:-http://localhost:8080}
OPA=${OPA:-http://localhost:8181}

wait_for() {
  for _ in $(seq 1 30); do
    curl -fs "$1" >/dev/null 2>&1 && return 0
    sleep 1
  done
  echo "timed out waiting for $1" >&2
  exit 1
}
wait_for "$OPA/health"
wait_for "$APP/healthz"

fails=0
check() { # expected, description, curl args...
  local expected=$1 desc=$2; shift 2
  local got
  got=$(curl -s -o /dev/null -w '%{http_code}' "$@")
  if [ "$got" = "$expected" ]; then
    echo "PASS $got  $desc"
  else
    echo "FAIL $got (want $expected)  $desc"
    fails=$((fails + 1))
  fi
}
tok() { echo "Authorization: Bearer $(cat "tokens/$1.jwt")"; }

check 200 "okta carol reads invoice"    -H "$(tok okta-carol)"  "$APP/invoices/42"
check 200 "netiq carol reads invoice"   -H "$(tok netiq-carol)" "$APP/invoices/42"
check 403 "okta alice reads invoice"    -H "$(tok okta-alice)"  "$APP/invoices/42"
check 403 "no token reads invoice"                              "$APP/invoices/42"
check 403 "agent: dave via support-copilot gets customer (confused deputy)" \
  -X POST -H "$(tok okta-dave)" -H "X-Agent-Id: support-copilot" "$APP/agent/tools/crm.get_customer"
check 200 "agent: bob via support-copilot gets customer" \
  -X POST -H "$(tok okta-bob)" -H "X-Agent-Id: support-copilot" "$APP/agent/tools/crm.get_customer"
check 200 "agent: carol via finance-agent transfer, approved by bob" \
  -X POST -H "$(tok okta-carol)" -H "X-Agent-Id: finance-agent" -H "Content-Type: application/json" \
  -d '{"approval":{"approved_by":"bob"}}' "$APP/agent/tools/payments.create_transfer"
check 403 "agent: carol via finance-agent transfer, no approval" \
  -X POST -H "$(tok okta-carol)" -H "X-Agent-Id: finance-agent" -H "Content-Type: application/json" \
  -d '{}' "$APP/agent/tools/payments.create_transfer"

if [ "$fails" -ne 0 ]; then
  echo "$fails check(s) failed"
  exit 1
fi
echo "all checks passed"
