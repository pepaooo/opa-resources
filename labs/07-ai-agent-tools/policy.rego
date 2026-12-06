# Lab 07: authorizing an AI agent that acts on behalf of a user.
#
# Input:
#   {
#     "token": "<the human user's JWT>",
#     "agent_id": "support-copilot",
#     "tool": "crm.get_customer",
#     "approval": {"approved_by": "bob"}   # optional, for high-risk tools
#   }
#
# Rules:
#   1. The agent must be registered and allowed to use the tool's permission.
#   2. The user it acts for must ALSO hold that permission. Effective rights =
#      agent rights ∩ user rights, so an agent can never be used to escalate.
#   3. High-risk tools need approval by a different person (human in the loop).
package lab07.agents

import data.identity
import data.org

# What each registered agent may ever do, whoever it acts for.
agents := {
	"support-copilot": {"customers:read", "tickets:read", "invoices:read"},
	"finance-agent": {"invoices:read", "payments:create"},
}

# Tool -> the permission it needs.
tools := {
	"crm.get_customer": "customers:read",
	"tickets.search": "tickets:read",
	"billing.get_invoice": "invoices:read",
	"payments.create_transfer": "payments:create",
	"iam.reset_mfa": "users:manage",
}

high_risk_tools := {"payments.create_transfer", "iam.reset_mfa"}

user := identity.from_token(input.token)

needed := tools[input.tool]

reasons contains "invalid or untrusted token" if not user

# Validate the input shape: a missing field must never skip a check.
reasons contains "missing agent_id" if not is_string(object.get(input, "agent_id", null))

reasons contains "missing tool" if not is_string(object.get(input, "tool", null))

reasons contains sprintf("unknown agent: %s", [input.agent_id]) if not agents[input.agent_id]

reasons contains sprintf("unknown tool: %s", [input.tool]) if not needed

reasons contains sprintf("agent %s is not allowed %s", [input.agent_id, needed]) if {
	not needed in agents[input.agent_id]
}

reasons contains sprintf("user %s is not allowed %s", [user.username, needed]) if {
	not needed in org.permissions_for_roles(user.roles)
}

reasons contains sprintf("tool %s requires approval by another person", [input.tool]) if {
	input.tool in high_risk_tools
	not approved_by_someone_else
}

approved_by_someone_else if {
	approver := input.approval.approved_by
	approver != user.username
	org.users[approver]
}

effective_permissions := agents[input.agent_id] & org.permissions_for_roles(user.roles) if {
	user
} else := set()

# Allow is POSITIVE: a valid user, a known agent, a known tool, and no
# reasons to deny. "No reasons" alone is not enough, because a reason whose
# inputs are missing is simply undefined.
default allow := false

allow if {
	user
	agents[input.agent_id]
	needed
	count(reasons) == 0
}

decision := {
	"allow": allow,
	"reasons": reasons,
	"effective_permissions": effective_permissions,
}
