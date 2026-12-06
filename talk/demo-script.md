# Demo script

Run everything from the **repo root**. Each demo lists the command, what to say,
and what you should see. Recorded output for each one is in `talk/recorded/`.

**Before the talk (the day before):**

```bash
brew install opa                                # or see labs/00-setup
docker pull openpolicyagent/opa:1.23.0 python:3.12-slim
cd demo && docker compose up -d --build && ./smoke.sh && cd ..
talk/record-fallback.sh                         # refresh the fallback recordings
```

Shortcut used below: `T(user)` means `data.tokens.mint(data.fixtures.okta_claims("user"))`.

---

## Demo 1: Rego basics (lab 01, section 2)

```bash
opa eval -f pretty -d labs/lib -d labs/01-rego-basics/policy.rego 'data.lab01.basics'
```

**Say:** "Rules are just named values computed from data. Everything here is derived from the org data."
**Expect:** `engineers`, `role_count` and the other rule values.

## Demo 2: Decide from a token (lab 04)

```bash
opa eval -f pretty -d labs/lib 'io.jwt.decode(data.tokens.mint(data.fixtures.okta_claims("carol")))[1]'
opa eval -f raw -d labs/lib -d labs/04-jwt-claims/policy.rego \
  'data.lab04.jwt.allow with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "action": "invoices:read"}'
```

**Say:** "This is what the IdP hands us. OPA verifies it, then decides. Change the action to `payments:approve` and it's false."
**Expect:** the claims, then `true`.

## Demo 3: Same policy, two providers (lab 05)

```bash
opa eval -f pretty -d labs/lib '[data.fixtures.okta_claims("bob"), data.fixtures.netiq_claims("bob")]'
for p in okta netiq; do
  opa eval -f raw -d labs/lib -d labs/05-vendor-neutral/policy.rego \
    "data.lab05.neutral.allow with input as {\"token\": data.tokens.mint(data.fixtures.${p}_claims(\"bob\")), \"action\": \"payments:approve\"}"
done
```

**Say:** "Same person, two very different tokens, the same answer. Only `labs/lib/identity.rego` knows the difference. Swapping IdPs touches one file."
**Expect:** two different claim objects, then `true` `true`.

## Demo 4: Separation of duties (lab 06)

```bash
opa eval -f pretty -d labs/lib -d labs/06-separation-of-duties/policy.rego \
  'data.lab06.sod.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("frank")), "request": {"id": "PAY-1001", "created_by": "frank", "amount": 5000}}'
opa eval -f pretty -d labs/lib -d labs/06-separation-of-duties/policy.rego 'data.lab06.sod.toxic_assignments'
```

**Say:** "frank *has* the approve role, so a pure role check would let him through. Context stops him. The same rule base produces the access-review report."
**Expect:** `allow: false`, reason `cannot approve your own request`; then frank listed as a toxic assignment.

## Demo 5: AI agent, confused deputy (lab 07)

```bash
opa eval -f pretty -d labs/lib -d labs/07-ai-agent-tools/policy.rego \
  'data.lab07.agents.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("dave")), "agent_id": "support-copilot", "tool": "crm.get_customer"}'
opa eval -f pretty -d labs/lib -d labs/07-ai-agent-tools/policy.rego \
  'data.lab07.agents.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "agent_id": "finance-agent", "tool": "payments.create_transfer", "approval": {"approved_by": "bob"}}'
```

**Say:** "The agent could read customers, but dave can't, so through the agent he still can't. For high-risk tools a *different* human must approve. In this lab the approval is just a name; in production it would be a signed approval token or a lookup in the workflow system."
**Expect:** denied with `user dave is not allowed customers:read`; then allowed.

## Demo 6: RAG filtering (lab 08)

```bash
opa eval -f pretty -d labs/lib -d labs/08-rag-filtering/policy.rego \
  'data.lab08.rag.allowed_ids with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "documents": [{"id": "d1", "department": "engineering", "classification": "public"}, {"id": "d3", "department": "finance", "classification": "confidential"}, {"id": "d4", "department": "security", "classification": "restricted", "acl_groups": ["iam-admin"]}]}'
opa eval --partial --unknowns input.document -d labs/lib -d labs/08-rag-filtering/policy.rego -f source \
  'data.lab08.rag.allowed(input.document, data.identity.normalize(data.fixtures.okta_claims("carol")))'
```

**Say:** "Search returned three docs; carol may see two. The second command turns the policy into a filter, which is how you'd push it into the vector database."
**Expect:** `["d1", "d3"]`; then a list of OR'ed conditions on `input.document.*`.

## Demo 7: Live architecture (Compose)

```bash
cd demo && ./smoke.sh
curl -s -X POST -H "Authorization: Bearer $(cat tokens/okta-bob.jwt)" -H "X-Agent-Id: support-copilot" \
  localhost:8080/agent/tools/crm.get_customer
```

1. **Live edit:** in `labs/07-ai-agent-tools/policy.rego`, remove `"customers:read"`
   from `support-copilot` and save. Rerun the curl: **403**. Then run
   `git checkout labs/07-ai-agent-tools/policy.rego`.
2. **Decision log:**
   ```bash
   docker compose logs --no-log-prefix opa | grep decision_id | tail -1
   ```
3. **Fail closed:**
   ```bash
   docker compose stop opa
   ```
   Rerun the curl: **503**. Then `docker compose start opa`.

**Say:** "The app has no idea what an agent or a role is. Policy changed, behavior changed, nothing redeployed. Every decision is logged. If OPA is down, nobody gets in."

## Demo 8: Policy as code

```bash
cd .. && scripts/test.sh
```

**Say:** "Every rule you saw has tests, including the attacks. GitHub runs them on every change, so access rules get code review."
**Expect:** all tests PASS.
