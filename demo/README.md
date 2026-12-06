# Demo: OPA in the architecture

Two containers: a tiny API and the OPA server it asks for every decision.

```
                      ┌──────────────────────────────┐
  client ──token──►   │  app  (Policy Enforcement)   │  builds input {method, path, token}
  (curl / AI agent)   │  demo/app/app.py   :8080     │  enforces allow / deny
                      └──────────────┬───────────────┘
                                     │ POST /v1/data/demo/api/decision
                                     ▼
                      ┌──────────────────────────────┐
                      │  OPA  (Policy Decision)      │  policies from labs/lib, demo/policies,
                      │  :8181   decision logs ─► stdout  labs/07-ai-agent-tools (live reload)
                      └──────────────────────────────┘

  Identity provider (OpenText/NetIQ, Okta, ...) only issues the token.
  Here the tokens are pre-minted in demo/tokens/ (simulated, test-only key).
```

The app contains **no authorization logic**. It doesn't know about roles,
groups, agents or approvals. Change the policy and its behavior changes, with no
redeploy.

## Run it

```bash
cd demo
docker compose up -d --build
./smoke.sh            # 8 requests, each must return the expected status
```

Stop it:

```bash
docker compose down
```

Regenerate the tokens if you change users or claims (`scripts/mint-tokens.sh` from the repo root).

## Try requests by hand

```bash
T=$(cat tokens/okta-carol.jwt)
curl -s -H "Authorization: Bearer $T" localhost:8080/invoices/42

T=$(cat tokens/netiq-carol.jwt)          # same person, other provider, same answer
curl -s -H "Authorization: Bearer $T" localhost:8080/invoices/42

T=$(cat tokens/okta-dave.jwt)            # AI agent, confused deputy -> 403 with reason
curl -s -X POST -H "Authorization: Bearer $T" -H "X-Agent-Id: support-copilot" \
  localhost:8080/agent/tools/crm.get_customer
```

Ask OPA directly (this is what the app does):

```bash
curl -s localhost:8181/v1/data/demo/api/decision \
  -d "{\"input\": {\"method\": \"GET\", \"path\": \"/invoices/42\", \"token\": \"$(cat tokens/okta-alice.jwt)\"}}"
```

## The live-edit moment

1. Run the bob request (`tokens/okta-bob.jwt`, `X-Agent-Id: support-copilot`,
   `crm.get_customer`). Result: **200**.
2. In `labs/07-ai-agent-tools/policy.rego`, remove `"customers:read"` from `support-copilot` and save.
3. Rerun the request. Result: **403** `agent support-copilot is not allowed customers:read`.
   OPA reloaded the policy (`--watch`). The app wasn't touched.
4. Put the line back with `git checkout labs/07-ai-agent-tools/policy.rego`.

If a reload ever doesn't pick up an edit, run `docker compose restart opa`.

## Decision logs (audit)

Every decision OPA makes is logged with its input, result and a `decision_id`:

```bash
docker compose logs opa | grep decision_id | tail -1
```

In production these are shipped to a SIEM or log platform. That gives the
"who was allowed what, and why" trail auditors ask for.

> **Notice:** the log contains the full bearer token from the input. Real
> deployments must mask it: OPA supports a `system.log.mask` policy that removes
> or redacts fields such as `/input/token` before the log is written. It's a
> good discussion point for an IAM audience.

## Fail closed

Stop OPA (`docker compose stop opa`) and call the app: it answers **503**, never
200. No decision means no access.
