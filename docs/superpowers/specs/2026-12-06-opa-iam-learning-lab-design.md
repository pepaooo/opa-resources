# OPA IAM Learning Lab — Design

Date: 2026-12-06
Status: Approved 2026-12-06

## Intent and why

The repo owner needs to learn Open Policy Agent (OPA) and give a **60-minute
presentation in two weeks** (around 2026-12-20) to their cybersecurity team,
whose work is mainly IAM. The talk is **general awareness**: show how OPA fits
the team's IAM work. It is not a sales pitch or an adoption decision.

Team context:
- Today they work with **OpenText** IAM products (the NetIQ line: Identity
  Manager, Access Manager, Advanced Authentication, Identity Governance).
- They are starting to work with **Okta**, and OpenText and Okta are partners.
- They want to stay **vendor-open**, so they may move to other products later.
- Two areas of interest: **(1) IAM** and **(2) AI authentication and
  authorization (AuthN + AuthZ)**.

This repo (`github.com/pepaooo/opa-resources`, kept in sync on GitHub) has two
jobs:
1. The owner's hands-on learning path for OPA and Rego.
2. The material and live demos for the talk.

### Core message of the talk

The identity provider (OpenText/NetIQ, Okta, or anything else) handles
**authentication** and supplies identity facts, such as groups, roles and
attributes, in a token. OPA handles **authorization**: it turns those facts
plus the request context into a decision. That decision is made in one place,
as code that can be tested, reviewed, versioned and audited. **OPA does not
depend on any one identity provider**, so changing providers does not mean
rewriting authorization logic. The same pattern covers AI agents and AI
document search.

## Goals

- A progressive learning path: Rego basics up to realistic IAM and AI
  policies, where each lab can be run and changed locally.
- Every policy has unit tests (`opa test`), and GitHub Actions runs those tests
  on every push. This is part of the demo ("policy as code").
- IAM scenarios the team will recognize: role-based access control (RBAC),
  attribute-based access control (ABAC), separation of duties (SoD), and
  decisions driven by JWT claims.
- **Vendor-neutral demo:** one policy gives the same decisions for a
  NetIQ/OpenText-style token and an Okta-style token. A thin normalization layer
  maps each provider's claim shape onto one internal identity model.
- AI scenarios:
  - **Agent tool authorization:** an AI agent acts on behalf of a user. OPA
    decides which tools the agent may call. The agent's effective permissions
    are the intersection of what the agent is allowed to do and what the user is
    allowed to do (no privilege escalation through the agent).
  - **RAG document filtering:** OPA decides which documents a given user's AI
    assistant may retrieve, so nothing leaks across permission boundaries.
- One small Docker Compose environment for live demos: an OPA server plus one
  tiny app that asks OPA for decisions over HTTP. It includes an AI-agent
  endpoint. Its purpose is to show where OPA sits in the architecture.
- A `talk/` folder with the 60-minute outline, a demo script, and a fallback
  plan for each live demo.

## Non-goals

- No integration with real Okta or OpenText tenants. Tokens and users are
  simulated, so the repo stays safe to keep public.
- No production hardening: no high-availability setup, no bundle signing
  infrastructure, no performance tuning.
- No Kubernetes, Terraform or Envoy use cases. They are mentioned at most in
  one slide about "where else OPA is used".
- No real LLM is required. The "agent" is simulated (scripted tool calls), so
  demos are deterministic and need no API keys.
- No finished slide deck file. The `talk/` folder holds the content; the owner
  builds slides in their own tool.

## Anti-goals (failure even if it technically works)

- Demos that fail on stage, or that need internet access or accounts to run.
- So much infrastructure that the policy lessons get lost.
- Anything that looks like real company data, real tenants or real
  credentials.
- Generic "allow GET /pets" examples that the IAM team cannot connect to their
  work.
- Advocating a vendor. The point is neutrality.

## Constraints

- Two weeks, one person learning as they go. Labs must be small and
  progressive.
- Runs on macOS with Docker (already installed). The `opa` CLI is not
  installed yet. Use Homebrew, or `docker run openpolicyagent/opa` as a
  fallback. Document both.
- Use OPA 1.x / Rego v1 syntax (`if`, `contains`, `import rego.v1` is not
  needed in 1.x). Pin the OPA version in Compose and in CI to the latest stable
  release at build time.
- Everything offline once images and the CLI are installed.

## Approaches considered

- **A. CLI labs only.** Numbered lab folders with policy, input and tests, run
  with `opa eval` and `opa test`. Simplest and safest, but it shows decisions
  without showing the architecture.
- **B. Full Docker Compose mini-environment.** Token issuer, sample API, agent
  gateway and RAG service, all calling OPA. Realistic, but too many moving
  parts for two weeks, risky on stage, and the plumbing buries the lessons.
- **C. Layered (chosen).** The labs from A as the learning path and the bulk of
  the demos, CI running tests, plus **one** small Compose demo for the
  architecture part, plus a `talk/` folder. Chosen by the owner because it
  balances learning, demo safety and showing OPA in context.

## Design

### Repo layout (proposed)

```
README.md                 # what this is, setup, lab index, how to run
labs/
  00-setup/               # install opa, first opa eval, Rego Playground pointer
  01-rego-basics/         # rules, defaults, sets, iteration, functions
  02-rbac/                # roles -> permissions
  03-abac/                # attributes: department, clearance, time, device
  04-jwt-claims/          # decode/verify tokens (io.jwt), decide from claims
  05-vendor-neutral/      # NetIQ-style + Okta-style tokens -> one model -> same decision
  06-separation-of-duties/# can't approve own request; toxic role combos
  07-ai-agent-tools/      # agent on-behalf-of user; tool allowlist; intersection rule
  08-rag-filtering/       # per-user document filtering for AI retrieval
demo/
  docker-compose.yml      # opa server + tiny app
  app/                    # small HTTP service that calls OPA's REST API
  policies/               # (or reuses labs/ policies via bundle/volume)
  README.md               # how to run, curl examples
talk/
  outline.md              # 60-min agenda with timings
  demo-script.md          # exact commands per demo, in order
  fallback.md             # what to show if a live demo fails
.github/workflows/opa-test.yml   # opa fmt --diff check + opa test on push/PR
```

### Each lab contains

- `README.md`: the concept, why it matters for IAM, commands to run, and a
  "try changing X" exercise.
- `policy.rego` (or a few small files), `*_test.rego`, `input*.json`, and
  `data.json` where needed.
- Tests that cover both allow and deny cases.

### Simulated identities and tokens

- One shared fictional organization (users, groups, roles, departments)
  reused across labs, so the story stays continuous.
- Two token "shapes" for the same users: a NetIQ/OpenText Access Manager–style
  shape and an Okta-style shape (for example, Okta's `groups` claim versus a
  different attribute naming in the NetIQ style). The exact claim shapes should
  be plausible, but they are illustrative and labeled as simulated. Do not
  claim they are exact vendor formats.
- JWTs are signed with a test key committed to the repo, clearly marked
  test-only, so `io.jwt.decode_verify` can be demonstrated offline.

### RAG filtering approach (lab 08) — design call, not owner-decided

- The main lab uses **per-document decisions**: OPA receives the user plus the
  candidate documents' metadata and returns the allowed subset. This is simple
  and consistent with the other labs.
- A short optional section shows **partial evaluation** (`opa eval --partial`)
  turning the policy into a filter applied *before* retrieval, as "how this
  scales". The talk says this honestly: the main demo filters after retrieval,
  and production systems push the filter into the search.
- RAG stays in the labs and is not part of the Compose app.

### Demo app

- Smallest reasonable service (language is the builder's call; Python or Go
  are both fine) with:
  - a normal resource endpoint (IAM decision), and
  - an "agent tool call" endpoint (AI decision), taking a user token plus an
    agent identity plus the requested tool.
- The app sends input to OPA's Data API and enforces the result. The point is
  to show the policy enforcement point (PEP) and policy decision point (PDP)
  split.
- Policies load from the repo so that editing a policy file and reloading
  changes behavior live. That's a good demo moment.
- Decision logging to the console is enabled, to show auditability.

### Talk (60 min) — starting outline, owner adjusts

- ~10 min: the problem (authorization scattered across apps) and AuthN vs
  AuthZ, mapped to OpenText/Okta.
- ~10 min: OPA basics and Rego (lab 01, quick).
- ~15 min: IAM demos (RBAC/ABAC, JWT, vendor-neutral, SoD).
- ~15 min: AI demos (agent tools, RAG filtering), then the Compose architecture
  demo.
- ~5 min: policy as code (tests, CI, decision logs).
- ~5 min: Q&A and where to go next.

## Decisions from review

- **Who writes the Rego (owner decided):** the builder delivers every lab
  complete: policies, tests, READMEs and "try changing X" exercises. The owner
  learns by reading, running and extending them. CI runs against the finished
  policies. Build the demo-critical pieces first (labs 04, 05, 07, 08, the
  Compose demo and `talk/`), then fill in the rest.
- **Presenting machine (assumed, owner to confirm):** the talk runs from this
  Mac. As cheap insurance anyway, `talk/fallback.md` includes recorded expected
  output for every demo, and the setup docs cover the standalone `opa` binary
  as well as Homebrew and Docker.

## Later, if time allows (not in this build)

The owner flagged these as valuable follow-ups after the core build. Keep the
layout open for them (for example, more `labs/NN-*` folders), but do not
build them now:
- Industry-standard OPA use cases: Kubernetes admission control
  (Gatekeeper), Terraform plan checks (conftest), Envoy external
  authorization, and other widely used integrations.
- A real LLM behind the AI-agent demo, replacing the scripted agent.

## Left to the builder

- Demo app language and framework.
- Exact fictional org data, claim names and token shapes (plausible,
  labeled as simulated).
- Whether the demo loads policies by volume mount or as a bundle.
- Lab ordering tweaks and splitting or merging labs if one gets too big.
- Formatting of READMEs.
