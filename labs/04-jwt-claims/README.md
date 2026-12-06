# Lab 04: Decisions from JWT claims

**Concept:** the identity provider authenticates the user and issues a signed
token (JWT). OPA **verifies** the token and makes the **authorization**
decision from the claims inside it.

**Why it matters for IAM:** this is the normal handoff between your IdP
(OpenText Access Manager, Okta, ...) and your applications. Today each app
usually re-implements "check the token, then check the groups". With OPA, that
logic is written once, as code, and tested.

## Files

- `policy.rego`: allow if the token is valid **and** its groups grant the action.
- `policy_test.rego`: happy path plus the attacks: expired, tampered, wrong issuer, garbage.
- Shared helpers in `labs/lib/`:
  - `tokens.rego` (mint/verify, test-only key)
  - `fixtures.rego` (simulated claims)
  - `org.rego` (roles → permissions)

## Run it

```bash
opa test -v labs/lib labs/04-jwt-claims
```

Evaluate with a token minted on the fly. The input is built inside the query, so no files are needed:

```bash
opa eval -f raw -d labs/lib -d labs/04-jwt-claims/policy.rego \
  'data.lab04.jwt.allow with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "action": "invoices:read"}'
# true
```

Look inside a token (decode only, no verification):

```bash
opa eval -f pretty -d labs/lib 'io.jwt.decode(data.tokens.mint(data.fixtures.okta_claims("carol")))[1]'
```

## What to notice

- `tokens.verify` checks the **signature**, **expiry**, **audience** and **issuer**.
  If any of them fails, it's *undefined*, and `default allow := false` takes over.
  Fail closed is the default, not something each app has to remember.
- Real IdPs sign with a private key and publish public keys (JWKS).
  `io.jwt.decode_verify` supports that too (`"cert"` / JWKS). The labs use a
  shared test secret only to stay offline.

## Try changing it

1. In the `opa eval` query, change the action to `payments:approve`. Result: `false`.
2. Now give carol the approver group:
   `object.union(data.fixtures.okta_claims("carol"), {"groups": ["payments-approver"]})`.
   Result: `true`. **The token's claims drive the decision.** Who controls group
   membership in the IdP controls access. That's an IAM governance point worth making.
