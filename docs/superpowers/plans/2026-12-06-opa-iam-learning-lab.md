# OPA IAM Learning Lab Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a repo of tested OPA/Rego labs, one Docker Compose demo and talk material that teach OPA and support a 60-minute IAM awareness talk.

**Architecture:** A shared Rego library (`labs/lib`) holds the fictional org, test-only JWT signing and verification, and the vendor-neutral identity normalization. It contains Rego files only, so it can be mounted into the demo OPA server. Numbered labs build on that library. The demo is an OPA server plus a dependency-free Python app that acts as the policy enforcement point. `talk/` holds the outline, the demo script and recorded fallback output.

**Tech Stack:** OPA 1.23.0 (Rego v1), Python 3.12 stdlib (demo app, `python:3.12-slim`), Docker Compose, Bash, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-06-opa-iam-learning-lab-design.md`

## Global Constraints

- OPA pinned to **1.23.0** everywhere (Compose image `openpolicyagent/opa:1.23.0`, CI `setup-opa` version). Confirm with `brew info opa` in Task 1; if a newer stable exists, use that one everywhere instead.
- Rego v1 syntax only (`if`, `contains`, no `import rego.v1`).
- Everything runs offline once the tools and images are installed. Use no real tenants, accounts, API keys or LLMs.
- All identities are fictional. The org is **"Ardent"**, and domains are `*.example`. Token shapes are labeled **simulated / illustrative**, never presented as exact vendor formats.
- Test signing secret: `TEST-ONLY-ardent-demo-signing-key-do-not-use`, labeled test-only wherever it appears.
- Audience claim `api://ardent`. Okta-style issuer `https://ardent.okta.example/oauth2/default`. NetIQ-style issuer `https://nam.ardent.example/nidp/oauth/nam`. Far-future `exp` `4102444800`.
- `labs/lib/` contains **only** `.rego` files (it is volume-mounted into OPA).
- Run `opa test` over `.rego` files only (via `scripts/test.sh`), never over whole directories, because lab `input.json` files would merge into `data` and conflict.
- Work on branch `opa-lab`, not `main`. Do not push; the owner pushes.
- Out of scope: Kubernetes, Terraform, Envoy, real LLM (spec "Later, if time allows").

## Review Focus

1. **OPA server unreachable:** the demo app must fail closed (HTTP 503 with no data), never allow. Pinned in Task 9 `test_opa_unreachable_fails_closed`.
2. **Missing or garbage `Authorization` header:** the app returns 403, not 500, and policies deny. Pinned in Task 4 `test_garbage_token_denied` and Task 9 `test_missing_auth_header_gives_empty_token`.
3. **Token with no groups/roles claim:** normalization yields an empty role set, and nothing is allowed. Pinned in Task 3 `test_missing_groups_claim_gives_no_roles`.
4. **RAG document with missing or unknown classification:** it is never returned, even to the highest-clearance user. Pinned in Task 7 `test_unclassified_document_never_allowed`.
5. **Agent tool call approved by the same user who requested it:** it is denied. Pinned in Task 6 `test_self_approval_of_high_risk_tool_denied`.

---

## File Structure

```
README.md                               # Task 13
scripts/test.sh                         # Task 1: fmt check + check --strict + opa test (rego only) + python tests
scripts/mint-tokens.sh                  # Task 10: writes demo/tokens/*.jwt
labs/lib/org.rego                       # Task 2: package org — users, roles, permissions, toxic pairs
labs/lib/fixtures.rego                  # Task 2: package fixtures — okta_claims(u), netiq_claims(u)
labs/lib/tokens.rego                    # Task 2: package tokens — secret, mint, verify
labs/lib/identity.rego                  # Task 3: package identity — normalize, from_token
labs/lib/*_test.rego                    # Tasks 2–3
labs/00-setup/{README.md,hello.rego,hello_test.rego}                     # Task 1
labs/01-rego-basics/{README.md,policy.rego,policy_test.rego,input.json}  # Task 12
labs/02-rbac/...                        # Task 12
labs/03-abac/...                        # Task 12
labs/04-jwt-claims/{README.md,policy.rego,policy_test.rego}              # Task 4
labs/05-vendor-neutral/...              # Task 5
labs/06-separation-of-duties/...        # Task 8
labs/07-ai-agent-tools/...              # Task 6
labs/08-rag-filtering/{README.md,policy.rego,policy_test.rego,partial-input.json,partial-expected.txt}  # Task 7
demo/policies/{api.rego,api_test.rego,agent.rego}                        # Task 10
demo/app/{app.py,test_app.py,Dockerfile}                                 # Task 9
demo/{docker-compose.yml,smoke.sh,README.md}                             # Task 10
demo/tokens/*.jwt                       # Task 10 (generated, committed)
talk/{outline.md,demo-script.md,fallback.md,record-fallback.sh}          # Task 11
talk/recorded/*.txt                     # Task 11 (generated, committed)
.github/workflows/opa-test.yml          # Task 13
```

Each lab README contains: the concept, why it matters for IAM, run commands, and a "Try changing X" exercise with the expected effect.

---

### Task 1: Toolchain, test runner, lab 00

**Files:**
- Create: `scripts/test.sh`, `labs/00-setup/README.md`, `labs/00-setup/hello.rego`, `labs/00-setup/hello_test.rego`, `.gitignore`

**Interfaces:**
- Produces: `scripts/test.sh` (exit 0 = all green); package `lab00.hello` with `greeting`.

- [ ] **Step 1:** `git checkout -b opa-lab`; `brew install opa`; `opa version` must print the pinned version (see Global Constraints).
- [ ] **Step 2: Write `scripts/test.sh`** (bash, `set -euo pipefail`, run from the repo root):
  - `REGO=$(find labs demo/policies -name '*.rego' 2>/dev/null | sort)`
  - `opa fmt --list --fail $REGO`
  - `opa check --strict $REGO`
  - `opa test -v $REGO`
  - if `demo/app/test_app.py` exists: `python3 -m unittest discover -s demo/app -v`
- [ ] **Step 3: Write the failing test** `labs/00-setup/hello_test.rego`:

```rego
package lab00.hello_test

import data.lab00.hello

test_greeting_uses_input_name if {
	hello.greeting == "hello, Ardent IAM" with input as {"name": "Ardent IAM"}
}
```

- [ ] **Step 4:** Run `scripts/test.sh`. Expected: FAIL (`hello.greeting` undefined).
- [ ] **Step 5:** Implement `package lab00.hello` with `greeting := sprintf("hello, %s", [input.name])`.
- [ ] **Step 6:** Run `scripts/test.sh`. Expected: PASS 1/1.
- [ ] **Step 7:** Write `labs/00-setup/README.md`: install via Homebrew, standalone binary download (`curl -L -o opa https://openpolicyagent.org/downloads/v1.23.0/opa_darwin_arm64_static`), or `docker run --rm -v "$PWD":/w -w /w openpolicyagent/opa:1.23.0 test -v labs/00-setup`. Include `opa eval -d labs/00-setup/hello.rego -I 'data.lab00.hello.greeting' <<< '{"name":"you"}'`, a pointer to the Rego Playground (play.openpolicyagent.org) and the VS Code OPA extension.
- [ ] **Step 8: Commit** `feat: toolchain, test runner and lab 00`.

### Task 2: Shared library — org, fixtures, tokens

**Files:**
- Create: `labs/lib/org.rego`, `labs/lib/fixtures.rego`, `labs/lib/tokens.rego`, `labs/lib/org_test.rego`, `labs/lib/tokens_test.rego`

**Interfaces:**
- Produces:
  - `data.org.users` — object `username -> {"department", "roles": array, "clearance": number, "employment": "employee"|"contractor"}`
  - `data.org.role_permissions` — object `role -> array of permission strings`
  - `org.permissions_for_roles(roles) -> set` (roles: any collection)
  - `org.user_permissions(username) -> set`
  - `data.org.toxic_pairs` — array of 2-element role arrays
  - `fixtures.okta_claims(username) -> object`, `fixtures.netiq_claims(username) -> object`
  - `data.tokens.secret`, `data.tokens.okta_issuer`, `data.tokens.netiq_issuer`, `data.tokens.audience`
  - `tokens.mint(claims) -> string` (HS256 JWT)
  - `tokens.verify(token) -> claims object` (undefined if the signature, exp, aud or issuer is invalid)

Org data (exact):

| user | department | roles | clearance | employment |
|---|---|---|---|---|
| alice | engineering | engineer | 2 | employee |
| bob | finance | finance-analyst, payments-approver | 3 | employee |
| carol | finance | finance-analyst, payments-creator | 2 | employee |
| dave | engineering | engineer | 1 | contractor |
| erin | security | iam-admin | 4 | employee |
| frank | finance | payments-creator, payments-approver | 2 | employee |

Role permissions (exact): `engineer: repo:read, repo:write, tickets:read` · `finance-analyst: invoices:read, customers:read` · `payments-creator: payments:create, invoices:read` · `payments-approver: payments:approve, invoices:read` · `iam-admin: users:read, users:manage, audit:read`. `toxic_pairs := [["payments-creator", "payments-approver"]]`.

Claim shapes (simulated):
- Okta-style: `{"iss": okta_issuer, "aud": audience, "sub": "<u>@ardent.example", "groups": <roles array>, "dept": <department>, "exp": 4102444800}`
- NetIQ-style: `{"iss": netiq_issuer, "aud": audience, "sub": "cn=<u>,ou=users,o=ardent", "mail": "<u>@ardent.example", "roles": ["cn=<role>,ou=roles,o=ardent", ...], "department": <department>, "exp": 4102444800}`

- [ ] **Step 1: Write failing tests** in `org_test.rego` and `tokens_test.rego`:

```rego
test_bob_permissions if {
	org.user_permissions("bob") == {"invoices:read", "customers:read", "payments:approve"}
}

test_mint_then_verify_roundtrip if {
	tokens.verify(tokens.mint(fixtures.okta_claims("carol"))).sub == "carol@ardent.example"
}

test_wrong_key_rejected if {
	t := io.jwt.encode_sign({"typ": "JWT", "alg": "HS256"}, fixtures.okta_claims("carol"), {"kty": "oct", "k": base64url.encode_no_pad("attacker-key")})
	not tokens.verify(t)
}

test_expired_rejected if {
	not tokens.verify(tokens.mint(object.union(fixtures.okta_claims("carol"), {"exp": 946684800})))
}

test_wrong_audience_rejected if {
	not tokens.verify(tokens.mint(object.union(fixtures.okta_claims("carol"), {"aud": "api://other"})))
}

test_untrusted_issuer_rejected if {
	not tokens.verify(tokens.mint(object.union(fixtures.okta_claims("carol"), {"iss": "https://evil.example"})))
}

test_netiq_claims_shape if {
	fixtures.netiq_claims("bob").roles == ["cn=finance-analyst,ou=roles,o=ardent", "cn=payments-approver,ou=roles,o=ardent"]
}
```

- [ ] **Step 2:** `scripts/test.sh` → FAIL (undefined refs).
- [ ] **Step 3:** Implement the three files. `mint` uses `io.jwt.encode_sign` with JWK `{"kty": "oct", "k": base64url.encode_no_pad(secret)}`. `verify` uses `io.jwt.decode_verify(token, {"secret": secret, "aud": audience})`, requires `valid == true` and `claims.iss in {okta_issuer, netiq_issuer}`. Put a `# TEST-ONLY` comment above `secret`.
- [ ] **Step 4:** `scripts/test.sh` → PASS.
- [ ] **Step 5: Commit** `feat(lib): fictional org, simulated token fixtures, test-only JWT signing`.

### Task 3: Shared library — vendor-neutral identity

**Files:**
- Create: `labs/lib/identity.rego`, `labs/lib/identity_test.rego`

**Interfaces:**
- Consumes: `tokens.verify`, `fixtures.*`, `data.org.users`
- Produces:
  - `identity.normalize(claims) -> {"username": string, "roles": set, "department": string, "source": "okta"|"netiq"}`
  - `identity.from_token(token) -> same` (undefined if the token is invalid)

- [ ] **Step 1: Write failing tests:**

```rego
test_both_providers_normalize_identically if {
	every u, _ in org.users {
		object.remove(identity.normalize(fixtures.okta_claims(u)), ["source"]) == object.remove(identity.normalize(fixtures.netiq_claims(u)), ["source"])
	}
}

test_netiq_bob_normalized if {
	identity.normalize(fixtures.netiq_claims("bob")) == {"username": "bob", "roles": {"finance-analyst", "payments-approver"}, "department": "finance", "source": "netiq"}
}

test_missing_groups_claim_gives_no_roles if {
	identity.normalize(object.remove(fixtures.okta_claims("alice"), ["groups"])).roles == set()
}

test_from_token_rejects_invalid if {
	not identity.from_token("not-a-jwt")
}
```

- [ ] **Step 2:** `scripts/test.sh` → FAIL.
- [ ] **Step 3:** Implement `normalize` with one function body per issuer. Okta: username = `split(sub, "@")[0]`, roles = set of `object.get(c, "groups", [])`, department = `dept`. NetIQ: username = `trim_prefix(split(sub, ",")[0], "cn=")`, roles = `{trim_prefix(split(dn, ",")[0], "cn=") | some dn in object.get(c, "roles", [])}`, department = `department`. Add a comment block explaining that this is the only file that knows vendor claim shapes.
- [ ] **Step 4:** `scripts/test.sh` → PASS.
- [ ] **Step 5: Commit** `feat(lib): vendor-neutral identity normalization`.

### Task 4: Lab 04 — JWT claims

**Files:** Create `labs/04-jwt-claims/{README.md,policy.rego,policy_test.rego}`

**Interfaces:**
- Consumes: `tokens.verify`, `org.permissions_for_roles`, `fixtures.okta_claims`
- Produces: package `lab04.jwt`, `default allow := false`; input `{"token", "action"}`. Okta tokens only (lab 05 adds NetIQ).

- [ ] **Step 1: Failing tests:** `test_carol_can_read_invoices` (allow, `invoices:read`), `test_carol_cannot_approve_payments` (not allow), `test_expired_token_denied`, `test_tampered_token_denied` (signed with `attacker-key`), `test_untrusted_issuer_denied`, `test_garbage_token_denied` (`"token": "not-a-jwt"`, `"action": "invoices:read"` → not allow). Build tokens inline with `tokens.mint(...)` / `object.union` as in Task 2.
- [ ] **Step 2:** `scripts/test.sh` → FAIL.
- [ ] **Step 3:** Implement: `allow if { claims := tokens.verify(input.token); input.action in org.permissions_for_roles(claims.groups) }`.
- [ ] **Step 4:** `scripts/test.sh` → PASS.
- [ ] **Step 5:** README. Show the inline-input eval pattern, which needs no files:
  `opa eval -d labs/lib -d labs/04-jwt-claims/policy.rego 'data.lab04.jwt.allow with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "action": "invoices:read"}'`
  Also show `io.jwt.decode` to inspect a token. Exercise: "add `payments-approver` to carol's groups in the minted claims and watch `payments:approve` flip to true."
- [ ] **Step 6: Commit** `feat(lab04): JWT claim-based decisions`.

### Task 5: Lab 05 — Vendor-neutral policy

**Files:** Create `labs/05-vendor-neutral/{README.md,policy.rego,policy_test.rego}`

**Interfaces:**
- Consumes: `identity.from_token`, `org.permissions_for_roles`
- Produces: package `lab05.neutral`, `default allow := false`, input `{"token", "action"}`

- [ ] **Step 1: Failing tests:**

```rego
test_same_decision_for_both_providers if {
	every u, _ in org.users {
		every a in ["repo:write", "invoices:read", "payments:approve", "users:manage"] {
			allow_for(fixtures.okta_claims(u), a) == allow_for(fixtures.netiq_claims(u), a)
		}
	}
}

allow_for(claims, action) := neutral.allow with input as {"token": tokens.mint(claims), "action": action}

test_netiq_bob_can_approve if {
	neutral.allow with input as {"token": tokens.mint(fixtures.netiq_claims("bob")), "action": "payments:approve"}
}

test_okta_dave_cannot_manage_users if {
	not neutral.allow with input as {"token": tokens.mint(fixtures.okta_claims("dave")), "action": "users:manage"}
}
```

- [ ] **Step 2:** FAIL → **Step 3:** implement `allow if { id := identity.from_token(input.token); input.action in org.permissions_for_roles(id.roles) }` → **Step 4:** PASS.
- [ ] **Step 5:** README: the "swap identity provider, keep policies" message, with a diagram in text (IdP → token → normalize → policy). Exercise: "add a third, made-up provider shape to `identity.normalize` and the lab 05 policy doesn't change."
- [ ] **Step 6: Commit** `feat(lab05): same policy across Okta-style and NetIQ-style tokens`.

### Task 6: Lab 07 — AI agent tool authorization

**Files:** Create `labs/07-ai-agent-tools/{README.md,policy.rego,policy_test.rego}`

**Interfaces:**
- Consumes: `identity.from_token`, `org.permissions_for_roles`
- Produces: package `lab07.agents`. Input `{"token", "agent_id", "tool", "approval"?: {"approved_by"}}`. `decision := {"allow": bool, "reasons": set of strings, "effective_permissions": set}`. Task 10 aliases this decision.

Data (in `policy.rego`, exact):
- `agents := {"support-copilot": {"customers:read", "tickets:read", "invoices:read"}, "finance-agent": {"invoices:read", "payments:create"}}`
- `tools := {"crm.get_customer": "customers:read", "tickets.search": "tickets:read", "billing.get_invoice": "invoices:read", "payments.create_transfer": "payments:create", "iam.reset_mfa": "users:manage"}`
- `high_risk_tools := {"payments.create_transfer", "iam.reset_mfa"}`

Reason strings (exact): `"invalid or untrusted token"`, `"unknown agent: %s"`, `"unknown tool: %s"`, `"agent %s is not allowed %s"`, `"user %s is not allowed %s"`, `"tool %s requires approval by another person"`.

- [ ] **Step 1: Failing tests:**
  - `test_carol_support_copilot_get_invoice_allowed` → `decision.allow == true`
  - `test_confused_deputy_blocked`: dave + support-copilot + `crm.get_customer` → `decision.reasons == {"user dave is not allowed customers:read"}`
  - `test_agent_cannot_exceed_its_scope`: erin + support-copilot + `iam.reset_mfa` → `"agent support-copilot is not allowed users:manage" in decision.reasons`
  - `test_high_risk_requires_approval`: carol + finance-agent + `payments.create_transfer`, no approval → reasons contains `"tool payments.create_transfer requires approval by another person"`
  - `test_high_risk_with_other_approver_allowed`: same with `{"approved_by": "bob"}` → allow
  - `test_self_approval_of_high_risk_tool_denied`: same with `{"approved_by": "carol"}` → not allow
  - `test_unknown_tool_denied`: `"tool": "shell.exec"` → reasons `== {"unknown tool: shell.exec"}`
  - `test_effective_permissions_is_intersection`: bob + support-copilot → `decision.effective_permissions == {"customers:read", "invoices:read"}`
  - Run at least one case with a NetIQ token.
- [ ] **Step 2:** FAIL → **Step 3:** implement. `allow := count(reasons) == 0`. `effective_permissions := agents[input.agent_id] & org.permissions_for_roles(user.roles)` (empty set when the token is invalid). → **Step 4:** PASS.
- [ ] **Step 5:** README: on-behalf-of delegation, the confused-deputy problem, least privilege as an intersection, human-in-the-loop for high-risk tools. Note that the agent is scripted (a real LLM is a later stretch). Exercise: "give support-copilot `users:manage` — erin's call now passes, dave's still doesn't. Why?"
- [ ] **Step 6: Commit** `feat(lab07): AI agent tool authorization`.

### Task 7: Lab 08 — RAG document filtering

**Files:** Create `labs/08-rag-filtering/{README.md,policy.rego,policy_test.rego,partial-input.json,partial-expected.txt}`

**Interfaces:**
- Consumes: `identity.from_token`, `data.org.users`
- Produces: package `lab08.rag`. Input `{"token", "documents": [{"id", "department", "classification"?, "acl_groups"?}]}`. Outputs `allowed_ids` (set) and `doc_allowed` (single doc as `input.document`, used for partial evaluation). Both call the same `allowed(doc, user)` function.

Rule: a doc is allowed when `levels[doc.classification] <= org.users[user].clearance` **and** (classification is `public` **or** `doc.department == user.department` **or** some `acl_groups` entry is in `user.roles`). `levels := {"public": 0, "internal": 1, "confidential": 2, "restricted": 3}`. A missing or unknown classification gives an undefined level, so the doc is denied.

Test docs (in test file): `d1` public/engineering · `d2` internal/finance · `d3` confidential/finance · `d4` restricted/security acl `["iam-admin"]` · `d5` internal/engineering acl `["finance-analyst"]` · `d6` security, **no classification**.

- [ ] **Step 1: Failing tests:** `allowed_ids` for dave `== {"d1", "d5"}`, carol `== {"d1", "d2", "d3", "d5"}`, erin `== {"d1", "d4"}`, alice `== {"d1", "d5"}`; `test_unclassified_document_never_allowed` (erin, d6 not in allowed_ids); `test_netiq_token_same_result` (carol, NetIQ token).
- [ ] **Step 2:** FAIL → **Step 3:** implement → **Step 4:** PASS.
- [ ] **Step 5:** `partial-input.json` = `{"token": "<carol Okta token minted via opa eval>"}`. Run
  `opa eval --partial --unknowns input.document -d labs/lib -d labs/08-rag-filtering/policy.rego -i labs/08-rag-filtering/partial-input.json -f pretty 'data.lab08.rag.doc_allowed'`
  and save the output to `partial-expected.txt`. Expected: residual queries over `input.document.classification`, `input.document.department` and `input.document.acl_groups`, with carol's values filled in.
- [ ] **Step 6:** README: post-retrieval filtering (this lab) vs pushing the filter into the search (partial evaluation). State plainly which one the main demo does. Exercise: "move d3 to `restricted` — who loses it?"
- [ ] **Step 7: Commit** `feat(lab08): RAG document filtering with partial-eval preview`.

### Task 8: Lab 06 — Separation of duties

**Files:** Create `labs/06-separation-of-duties/{README.md,policy.rego,policy_test.rego}`

**Interfaces:**
- Consumes: `identity.from_token`, `org.*`
- Produces: package `lab06.sod`. Input `{"token", "request": {"id", "created_by", "amount"}}` (action is approve). `decision := {"allow", "reasons"}`. `toxic_assignments` — set of `{"user", "roles"}` over all org users.

Reasons (exact): `"cannot approve your own request"`, `"user %s lacks payments:approve"`, `"amount %d requires clearance 3"` (amounts > 10000).

- [ ] **Step 1: Failing tests:** bob approves carol's 5000 → allow; carol approves her own → `"cannot approve your own request" in reasons` (also lacks approve); bob approves 20000 → allow; frank approves carol's 20000 → reasons `== {"amount 20000 requires clearance 3"}`; `toxic_assignments == {{"user": "frank", "roles": ["payments-creator", "payments-approver"]}}`.
- [ ] **Step 2:** FAIL → **Step 3:** implement → **Step 4:** PASS.
- [ ] **Step 5:** README: SoD at transaction time (decision) vs SoD in access reviews (`toxic_assignments`, an IGA-style report). Exercise: "add a toxic pair `iam-admin` + `payments-approver`."
- [ ] **Step 6: Commit** `feat(lab06): separation of duties`.

### Task 9: Demo app (Python, stdlib only)

**Files:** Create `demo/app/app.py`, `demo/app/test_app.py`, `demo/app/Dockerfile`

**Interfaces:**
- Produces (in `app.py`):
  - `bearer_token(headers) -> str` (`""` when missing or malformed)
  - `build_api_input(method: str, path: str, headers) -> dict` → `{"method", "path", "token"}`
  - `build_agent_input(tool: str, headers, body: dict) -> dict` → `{"token", "agent_id": headers["X-Agent-Id"] or "", "tool", "approval": body.get("approval")}` (omit `approval` if None)
  - `query_opa(decision_path: str, input: dict, opa_url: str) -> dict` — POST `{opa_url}/v1/data/{decision_path}`; returns `result`; raises `OpaUnavailable` on connection error, timeout (2 s) or a missing `result`
  - `handle(method, path, headers, body, opa=query_opa) -> (status: int, payload: dict)`
  - Routes: `GET /invoices/<id>` → `demo/api/decision`; `POST /payments` → `demo/api/decision`; `POST /agent/tools/<tool>` → `demo/agent/decision`; `GET /healthz` → 200. Anything else → 404.
  - Decision allowed → 200 `{"result": <fake payload>, "decision": ...}`; denied → 403 `{"error": "forbidden", "reasons": sorted list}`; `OpaUnavailable` → 503 `{"error": "policy engine unavailable"}`.
  - `OPA_URL` env (default `http://localhost:8181`), listens on `:8080`, and logs one line per request with the decision.
- [ ] **Step 1: Failing tests** (`unittest`, injecting a fake `opa`):
  - `test_missing_auth_header_gives_empty_token`: `build_api_input("GET", "/invoices/42", {})["token"] == ""`
  - `test_allowed_decision_returns_200`, `test_denied_decision_returns_403_with_reasons`
  - `test_opa_unreachable_fails_closed`: fake raises `OpaUnavailable` → status 503 and no `"result"` key
  - `test_agent_input_includes_agent_header_and_approval`
  - `test_unknown_route_404`
- [ ] **Step 2:** `python3 -m unittest discover -s demo/app -v` → FAIL.
- [ ] **Step 3:** Implement with `http.server.ThreadingHTTPServer` and `urllib.request`. Dockerfile: `FROM python:3.12-slim`, copy `app.py`, `CMD ["python", "app.py"]`.
- [ ] **Step 4:** Tests pass; `scripts/test.sh` → PASS.
- [ ] **Step 5: Commit** `feat(demo): stdlib Python PEP that fails closed`.

### Task 10: Demo policies, Compose, tokens, smoke test

**Files:** Create `demo/policies/api.rego`, `demo/policies/api_test.rego`, `demo/policies/agent.rego`, `demo/docker-compose.yml`, `demo/smoke.sh`, `demo/README.md`, `scripts/mint-tokens.sh`, `demo/tokens/*.jwt`

**Interfaces:**
- Consumes: `identity.from_token`, `org.permissions_for_roles`, `data.lab07.agents.decision`, app routes from Task 9
- Produces: `data.demo.api.decision` (`{"allow", "reasons", "user"}`; `GET /invoices/*` needs `invoices:read`, `POST /payments` needs `payments:create`, reason `"user %s is not allowed %s"`, `"invalid or untrusted token"`, `"no policy for %s %s"`); `data.demo.agent.decision := data.lab07.agents.decision`.

- [ ] **Step 1: Failing tests** in `api_test.rego`: Okta carol `GET /invoices/42` → allow; NetIQ carol same → allow; alice → reasons `{"user alice is not allowed invoices:read"}`; `""` token → reasons `{"invalid or untrusted token"}`; `DELETE /invoices/42` → reasons `{"no policy for DELETE /invoices/42"}`.
- [ ] **Step 2:** FAIL → **Step 3:** implement `api.rego` + `agent.rego` → **Step 4:** `scripts/test.sh` PASS. Note: `agent.rego` needs lab 07 loaded; `test.sh` already loads all rego.
- [ ] **Step 5:** `scripts/mint-tokens.sh`: for each user in alice bob carol dave erin frank and each provider okta netiq, `opa eval -f raw -d labs/lib "data.tokens.mint(data.fixtures.${p}_claims(\"$u\"))" > demo/tokens/$p-$u.jwt`. Run it.
- [ ] **Step 6:** `demo/docker-compose.yml`:
  - `opa`: image `openpolicyagent/opa:1.23.0`, command `run --server --addr=:8181 --watch --set=decision_logs.console=true /policies/lib /policies/demo /policies/lab07.rego`, read-only volumes `../labs/lib:/policies/lib`, `./policies:/policies/demo`, `../labs/07-ai-agent-tools/policy.rego:/policies/lab07.rego`, port `8181:8181`
  - `app`: build `./app`, env `OPA_URL=http://opa:8181`, port `8080:8080`, `depends_on: [opa]`
- [ ] **Step 7:** `demo/smoke.sh` (`set -euo pipefail`; waits up to 30 s for `/healthz` and for OPA `/health`). It asserts these HTTP codes and prints PASS/FAIL per line, exiting non-zero on any failure:
  - `GET /invoices/42` okta-carol 200 · netiq-carol 200 · okta-alice 403 · no header 403
  - `POST /agent/tools/crm.get_customer` `X-Agent-Id: support-copilot` okta-dave 403 · okta-bob 200
  - `POST /agent/tools/payments.create_transfer` `X-Agent-Id: finance-agent` okta-carol body `{"approval":{"approved_by":"bob"}}` 200 · body `{}` 403
- [ ] **Step 8:** `cd demo && docker compose up -d --build && ./smoke.sh`. Expected: all PASS. Then `docker compose logs opa | grep decision_id` shows decision log lines. Then `docker compose down`.
- [ ] **Step 9:** `demo/README.md`: architecture in text (client → app/PEP → OPA/PDP; IdP only mints tokens), run commands, curl examples, the live-edit moment (edit `labs/07-ai-agent-tools/policy.rego`, OPA `--watch` reloads, rerun curl), and a note that if a reload doesn't pick up an edit, run `docker compose restart opa`.
- [ ] **Step 10: Commit** `feat(demo): compose demo with OPA PDP, Python PEP and smoke test`.

### Task 11: Talk material

**Files:** Create `talk/outline.md`, `talk/demo-script.md`, `talk/fallback.md`, `talk/record-fallback.sh`, `talk/recorded/*.txt`

**Interfaces:** Consumes every lab and demo command above.

- [ ] **Step 1:** `talk/outline.md`, 60 min, using the spec's timing blocks. Each block has its key points, the lab or demo it uses, and one "IAM takeaway" line. Cover: AuthN vs AuthZ mapped to OpenText/NetIQ and Okta; PEP/PDP; policy as code; AI agents (confused deputy, intersection, approval); RAG filtering; where else OPA is used (one slide: Kubernetes, Terraform, Envoy — awareness only); Q&A seed questions.
- [ ] **Step 2:** `talk/demo-script.md`: numbered demos, each with the exact command(s), what to say and the expected result. Order: 04, 05, 06, 07, 08, Compose (smoke plus the live edit), CI/tests (`scripts/test.sh`), decision logs.
- [ ] **Step 3:** `talk/record-fallback.sh`: runs every non-interactive demo command in order and writes `talk/recorded/NN-name.txt` (command + output). Compose demos are recorded only if `docker compose ps` shows the stack is up.
- [ ] **Step 4:** Bring the stack up, run `talk/record-fallback.sh` and take the stack down. Expected: one file per demo, and none contain `error`.
- [ ] **Step 5:** `talk/fallback.md`: per demo, the symptom → what to do (Docker down → show `talk/recorded/`; `opa` missing → `docker run` form; no network → images are pre-pulled: `docker pull openpolicyagent/opa:1.23.0 python:3.12-slim` the day before).
- [ ] **Step 6: Commit** `docs(talk): outline, demo script, fallback with recorded output`.

### Task 12: Labs 01–03 — basics, RBAC, ABAC

**Files:** Create `labs/01-rego-basics/*`, `labs/02-rbac/*`, `labs/03-abac/*` (README, policy, policy_test, `input.json` for `opa eval -i` practice)

**Interfaces:**
- Consumes: `data.org.*`
- Produces: `lab01.basics` (`engineers` set, `role_count` object, `is_finance(u)` function, `default anyone_restricted := false`); `lab02.rbac` (`default allow := false`, input `{"user", "action"}`); `lab03.abac` (`default allow := false`, input `{"user", "action", "resource": {"department", "classification"}, "context": {"hour", "device_managed"}}`)

- [ ] **Step 1: Failing tests:**
  - lab01: `engineers == {"alice", "dave"}`; `role_count.bob == 2`; `is_finance("carol")`; `not is_finance("alice")`
  - lab02: bob `payments:approve` allow; alice `payments:approve` deny; unknown user `mallory` deny
  - lab03: alice reading engineering/internal at hour 10 on a managed device → allow; same on an unmanaged device → deny; dave (contractor) at hour 20 → deny, at hour 10 → allow; alice reading engineering/restricted → deny (clearance 2 < 3)
- [ ] **Step 2:** FAIL → **Step 3:** implement (lab03 reuses the `levels` idea from lab 08, defined locally; time comes from input, not `time.now_ns`, so tests are deterministic) → **Step 4:** `scripts/test.sh` PASS.
- [ ] **Step 5:** READMEs, ordered as a learning path: rules/defaults/undefined, sets and iteration, comprehensions, functions, `opa eval -i input.json` and `opa eval --explain=notes`. Lab 03 README explains RBAC vs ABAC for IAM.
- [ ] **Step 6:** Add a short lab 01 demo to `talk/demo-script.md` and rerun `talk/record-fallback.sh`.
- [ ] **Step 7: Commit** `feat(labs): rego basics, RBAC and ABAC`.

### Task 13: CI and README

**Files:** Create `.github/workflows/opa-test.yml`; Modify `README.md`

- [ ] **Step 1:** Workflow on `push` and `pull_request`, with two jobs:
  - `policies`: checkout, `open-policy-agent/setup-opa@v2` with `version: 1.23.0`, `actions/setup-python@v5` with `3.12`, `scripts/test.sh`
  - `demo`: checkout, `cd demo && docker compose up -d --build && ./smoke.sh`, always `docker compose down`
- [ ] **Step 2:** `README.md`: what this is (OPA learning lab + IAM talk material; fictional data, test-only key); a 5-line quick start (`brew install opa`, `scripts/test.sh`, `cd demo && docker compose up`); a lab index table (lab → concept → IAM relevance); a link to `talk/`; and the "Later" list from the spec.
- [ ] **Step 3:** `scripts/test.sh` passes locally; `actionlint` if installed (otherwise skip). Workflow is confirmed green after the owner pushes.
- [ ] **Step 4: Commit** `ci: run policy tests and demo smoke test on push`.
