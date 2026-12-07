# opa-resources

A hands-on lab for learning **Open Policy Agent (OPA)** and its policy
language, **Rego**, through **IAM** and **AI authN/authZ** scenarios. It also holds the
material for an OPA awareness talk aimed at an IAM / cybersecurity team.

**Core idea:** the identity provider (OpenText/NetIQ, Okta, ...) proves *who you
are*. OPA decides *what you may do*, as code that is vendor-neutral, tested and
auditable.

> All people, companies, tokens and data here are **fictional**. Token shapes are
> **simulated** to illustrate how providers differ; they are not exact vendor
> formats. The JWT signing key in `labs/lib/tokens.rego` is **test-only** and public on purpose.

## Quick start

```bash
brew install opa                      # OPA 1.23.0; other options in labs/00-setup
scripts/test.sh                       # format check + strict compile + all policy & app tests
cd demo && docker compose up -d --build && ./smoke.sh   # live demo: OPA + a tiny API
```

**New here? Follow [STUDY-PLAN.md](STUDY-PLAN.md)**, a day-by-day checklist from
first policy to talk rehearsal.

## Labs

Work through them in order. Each folder has a README with the concept, why it matters for
IAM, commands to run, and a "try changing it" exercise.

| Lab | Concept | IAM relevance |
|---|---|---|
| [00-setup](labs/00-setup) | Install, first policy, first test | — |
| [01-rego-basics](labs/01-rego-basics) | Rules, sets, functions, defaults, input | Reading policies others write |
| [02-rbac](labs/02-rbac) | Role → permission | The classic IAM model, made reviewable |
| [03-abac](labs/03-abac) | Attributes + context (time, device) | Conditional access as code |
| [04-jwt-claims](labs/04-jwt-claims) | Verify a token, decide from claims | The IdP → app handoff |
| [05-vendor-neutral](labs/05-vendor-neutral) | Same policy for NetIQ-style and Okta-style tokens | Change IdPs without rewriting rules |
| [06-separation-of-duties](labs/06-separation-of-duties) | Self-approval, toxic role pairs | Runtime SoD + access-review report |
| [07-ai-agent-tools](labs/07-ai-agent-tools) | Agent acting on behalf of a user | Confused deputy, least privilege, human-in-the-loop |
| [08-rag-filtering](labs/08-rag-filtering) | Per-user document filtering for AI retrieval | Keep AI from bypassing source permissions |

Shared building blocks live in [`labs/lib`](labs/lib):

- `org.rego`: the fictional org
- `tokens.rego`: JWT mint/verify
- `fixtures.rego`: simulated claims
- `identity.rego`: vendor normalization

## Demo

[`demo/`](demo) runs OPA next to a small Python API that enforces OPA's decisions,
including an AI-agent endpoint. It shows:

- live policy edits with no redeploy
- decision logs
- fail closed when OPA is down

## Talk

[`talk/`](talk) contains:

- [outline.md](talk/outline.md): the 60-minute agenda
- [demo-script.md](talk/demo-script.md): exact commands and talking points
- [fallback.md](talk/fallback.md) and `talk/recorded/`: what to show if a live demo fails

## CI

[`.github/workflows/opa-test.yml`](.github/workflows/opa-test.yml) runs on every push and pull request:

- `scripts/test.sh` (policy tests, formatting, strict checks, app unit tests)
- the Compose smoke test

## Later, if time allows

- Industry use cases:
  - Kubernetes admission control (Gatekeeper)
  - Terraform plan checks (conftest)
  - Envoy external authorization
- A real LLM behind the AI-agent demo instead of scripted tool calls.

## Learn more

- OPA docs: https://www.openpolicyagent.org/docs
- Rego Playground: https://play.openpolicyagent.org
- Design notes for this repo: [docs/superpowers/specs](docs/superpowers/specs)
