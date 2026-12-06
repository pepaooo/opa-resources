# Talk outline: OPA for IAM (60 min)

**Audience:** cybersecurity team, IAM focus.
**Goal:** general awareness. Show where OPA fits next to the IAM work we already
do (OpenText/NetIQ, Okta) and in the new AI authN/authZ problems.
**One-line message:** *The identity provider proves who you are. OPA decides what you may do, as
code that's vendor-neutral, tested and auditable.*

Demo commands are in [demo-script.md](demo-script.md). If anything fails, use [fallback.md](fallback.md).

---

## 1. The problem (0:00–0:10)

- Authentication vs authorization. IAM tools are strong at the first; the second
  is scattered across every application (if/else on groups, hard-coded role names).
- Consequences: inconsistent rules, hard to audit ("who can approve payments, and
  where is that decided?"), and slow, risky changes.
- Where our tools sit:
  - **OpenText / NetIQ** (Access Manager, Identity Manager, Identity Governance) and
    **Okta**: identities, groups, attributes, SSO, tokens. They feed authorization.
  - **Inside applications and APIs**, the fine-grained decision is usually custom code.
    That's the gap OPA fills.
- **PEP / PDP:** the application *enforces*; a policy engine *decides*.

**IAM takeaway:** authorization logic is IAM's business too, but today it lives in app code we don't see.

## 2. OPA in 10 minutes (0:10–0:20)

- What it is: an open-source, general-purpose policy engine (CNCF graduated).
  JSON in, decision out. Runs as a sidecar, a service or a library.
- **Rego** in 3 ideas: rules, `default` deny, data + input. Show lab 01 quickly, or
  the Rego Playground.
- Policies are files, so they get Git, code review, tests and CI.

**IAM takeaway:** OPA doesn't replace your IdP or IGA. It consumes what they produce.

## 3. IAM demos (0:20–0:35)

| Demo | Lab | Point |
|---|---|---|
| Decide from a signed token | 04 | Verify signature/expiry/issuer/audience, then check groups. Fail closed. |
| **Same policy, two providers** | 05 | NetIQ-style and Okta-style tokens give identical decisions. Swap IdPs without rewriting rules. |
| Separation of duties | 06 | Runtime ("can't approve your own request") + governance report (toxic role pairs). |

**IAM takeaway:** vendor neutrality is a design property you get by normalizing identity once.

## 4. AI authN + authZ (0:35–0:50)

- AI agents are new **non-human identities** acting **on behalf of** humans.
- **Lab 07: agent tool authorization.**
  - Confused deputy: dave can't use the support copilot to read customer data he can't read himself.
  - Effective rights = agent ∩ user.
  - High-risk tools need approval by *another* person.
- **Lab 08: RAG filtering.**
  - The AI assistant only retrieves documents the user is cleared for and needs.
  - Be precise: the demo filters after retrieval. Partial evaluation shows how to push the filter into the search.
- **Live architecture demo (Compose).**
  - The app has zero authorization code.
  - Edit the policy live, and behavior changes with no redeploy.
  - Stop OPA, and the app fails closed.

**IAM takeaway:** the same identity data and policy engine cover humans, services and AI agents.

## 5. Policy as code and audit (0:50–0:55)

- `scripts/test.sh`: 58+ policy tests, including the attacks (expired, tampered, untrusted issuer).
- GitHub Actions runs them on every change (the CI badge / run).
- Decision logs: every decision with input, result and ID, ready to ship to the SIEM.
  Point out that the demo log contains the raw token. In production, mask it (`system.log.mask`).
- Where else OPA is used (awareness only):
  - Kubernetes admission control (Gatekeeper)
  - Terraform plan checks (conftest)
  - Envoy / API gateways (external authorization)
  - CI/CD guardrails

**IAM takeaway:** access rules become reviewable, testable and auditable artifacts.

## 6. Q&A (0:55–1:00)

Seed questions, in case the room is quiet:
- *"Does OPA replace Okta / OpenText?"* No. They authenticate and manage identities; OPA decides.
- *"Where does the data come from?"* Token claims plus data pushed or pulled into OPA (bundles).
  For example, org data exported from the IGA.
- *"Performance?"* Decisions are in-memory and typically sub-millisecond. It runs next to the app.
- *"Who writes policies?"* Shared ownership: security and IAM define the rules, app teams integrate. It's all reviewed via pull requests.
- *"What about AI agents with real LLMs?"* The policy is the same. The LLM only chooses which tool to request.
