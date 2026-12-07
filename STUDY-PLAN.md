# Study plan: two weeks to the OPA talk

Tick the boxes as you go: edit this file, or tick them on GitHub. The talk is planned for **around 2026-12-20**.

**How to work through each lab:**

1. Read its README.
2. Run the commands it gives.
3. Do the "Try changing it" exercise. Break something on purpose, run
   `scripts/test.sh`, and read which test fails and why.
4. Undo with `git checkout <file>`, or commit the change if you want to keep it.

**Tools:**

- `opa` and Docker (already installed).
- VS Code with the "Open Policy Agent" extension (optional).
- The [Rego Playground](https://play.openpolicyagent.org) for quick experiments.

---

## Week 1: learn OPA

### Days 1–2: Rego basics

- [ ] [Lab 00](labs/00-setup): run `opa version`, the first `opa eval` and `scripts/test.sh`
- [ ] [Lab 01](labs/01-rego-basics): the six ideas (set, object, function, `default`, comprehension, `input`)
- [ ] Explain in your own words why *undefined* is not the same as `false`
- [ ] [Lab 02](labs/02-rbac): RBAC. Do the "blast radius" exercise

### Day 3: attributes and the shared library

- [ ] [Lab 03](labs/03-abac): ABAC. Use `--explain=full` to see why dave is denied
- [ ] Read [labs/lib](labs/lib): `org.rego`, `tokens.rego`, `fixtures.rego`, `identity.rego`

### Days 4–5: tokens and vendor neutrality (your strongest IAM message)

- [ ] [Lab 04](labs/04-jwt-claims): decode a token, then break it (expired, wrong key, wrong issuer)
- [ ] [Lab 05](labs/05-vendor-neutral): same policy, Okta-style and NetIQ-style tokens
- [ ] Do the "add a third provider" exercise
- [ ] Be able to explain: *the IdP authenticates, OPA authorizes, and normalization makes it vendor-neutral*

### Day 6: separation of duties

- [ ] [Lab 06](labs/06-separation-of-duties): self-approval decision and toxic-pair report
- [ ] Be able to explain why RBAC alone lets frank approve his own payment

### Days 7–8: AI authN + authZ

- [ ] [Lab 07](labs/07-ai-agent-tools): confused deputy, agent ∩ user rights, human approval
- [ ] Read the "approval is simplified" note. Expect this question from the team
- [ ] [Lab 08](labs/08-rag-filtering): filter documents per user
- [ ] Run the partial-evaluation preview and explain post- vs pre-retrieval filtering

---

## Week 2: prepare the talk

### Day 9: the live demo

- [ ] `cd demo && docker compose up -d --build && ./smoke.sh`
- [ ] Do the live edit (allowed, then forbidden, then revert)
- [ ] Read a decision log line. Note that the token is logged and should be masked in production
- [ ] Stop OPA and watch the app answer 503 (fail closed)

### Days 10–11: slides

- [ ] Build slides from [talk/outline.md](talk/outline.md) in your own tool
- [ ] One architecture slide (diagram in [demo/README.md](demo/README.md))
- [ ] One "where else OPA is used" slide (Kubernetes, Terraform, Envoy), awareness only

### Days 12–13: rehearse

- [ ] Full run-through out loud with [talk/demo-script.md](talk/demo-script.md), timed to 60 minutes
- [ ] Second run-through. Cut anything that runs long
- [ ] Practice one fallback: pretend Docker failed and use `talk/recorded/`
- [ ] Prepare answers to the Q&A seed questions in the outline

### Day before the talk

- [ ] `docker pull openpolicyagent/opa:1.23.0 python:3.12-slim`
- [ ] `cd demo && docker compose up -d --build && ./smoke.sh`
- [ ] `talk/record-fallback.sh` (refresh backup recordings with the stack running)
- [ ] Check the [GitHub Actions run](https://github.com/pepaooo/opa-resources/actions) is green (you'll show it)
- [ ] Laptop: charger, display adapter, terminal font size large, notifications off

---

## After the talk (if time allows)

- [ ] Industry use cases:
  - Kubernetes (Gatekeeper)
  - Terraform (conftest)
  - Envoy external authorization
- [ ] A real LLM behind the agent demo
