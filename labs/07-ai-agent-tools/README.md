# Lab 07: Authorizing AI agents (on behalf of a user)

**Concept:** an AI agent (copilot, assistant, automation) calls tools *on
behalf of* a human. Two identities are involved: the **agent** and the
**user**. Authorization has to consider both.

**Why it matters for IAM:** agents are new non-human identities with broad
API access. Without a policy, a low-privilege user can ask a powerful agent to
do something they couldn't do themselves. That is the classic **confused
deputy**. OPA makes the rule explicit, central and testable.

> The agent here is **scripted**. The lab authorizes the tool call the agent
> wants to make. Plugging in a real LLM is a later stretch goal. The policy
> wouldn't change, because the LLM only decides *which* tool to request.

## The rules

1. **Registered agents only:** each agent has a fixed set of permissions (`agents`).
2. **Intersection, not union:** effective rights = agent rights ∩ user rights.
   The agent can never do more than the user, and never more than it was built for.
3. **Human in the loop:** high-risk tools (`payments.create_transfer`,
   `iam.reset_mfa`) need approval by **another** person. Self-approval is
   rejected (the same separation-of-duties idea as lab 06).
4. **Explain every denial:** `decision.reasons` says why. That helps users, and it's
   gold for audit.
5. **Allow is positive:** `default allow := false`, and `allow` requires a valid user,
   a known agent and a known tool, **plus** no reasons to deny. "No reasons" alone
   would fail *open* if a field were missing, because a reason built from a missing
   field is simply undefined. The tests cover missing `tool` and `agent_id`.

> **Approval in this lab is simplified.** `approval.approved_by` is just a name
> sent in the request, so carol could type "bob" herself. In production the
> approval must be **verifiable**: for example a signed approval token from the
> approver (verify it with `tokens.verify`, like the user token), or a lookup by
> request ID in the workflow/ITSM system, pushed to OPA as data. Expect this
> question from an IAM audience.

## Run it

```bash
opa test -v labs/lib labs/07-ai-agent-tools
```

Confused deputy. dave (an engineer) asks the support copilot for customer data:

```bash
opa eval -f pretty -d labs/lib -d labs/07-ai-agent-tools/policy.rego \
  'data.lab07.agents.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("dave")), "agent_id": "support-copilot", "tool": "crm.get_customer"}'
# allow: false, reasons: ["user dave is not allowed customers:read"]
```

bob asks the same thing. Allowed, and you can see his effective rights through this agent:

```bash
opa eval -f pretty -d labs/lib -d labs/07-ai-agent-tools/policy.rego \
  'data.lab07.agents.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("bob")), "agent_id": "support-copilot", "tool": "crm.get_customer"}'
```

High-risk tool. carol's finance agent wants to create a transfer; add or remove the approval:

```bash
opa eval -f pretty -d labs/lib -d labs/07-ai-agent-tools/policy.rego \
  'data.lab07.agents.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "agent_id": "finance-agent", "tool": "payments.create_transfer", "approval": {"approved_by": "bob"}}'
```

## Try changing it

Give `support-copilot` the `users:manage` permission in `agents`, then ask it
to call `iam.reset_mfa` as **erin** (iam-admin) and as **dave** (engineer).
Erin's call now passes the agent check but is still flagged as high-risk. Dave's
is still blocked by the user check. *Why?* Because effective rights are an
intersection.
