package lab07.agents_test

import data.fixtures
import data.lab07.agents
import data.tokens

okta(u) := tokens.mint(fixtures.okta_claims(u))

netiq(u) := tokens.mint(fixtures.netiq_claims(u))

test_carol_support_copilot_get_invoice_allowed if {
	d := agents.decision with input as {"token": okta("carol"), "agent_id": "support-copilot", "tool": "billing.get_invoice"}
	d.allow == true
	d.reasons == set()
}

test_confused_deputy_blocked if {
	d := agents.decision with input as {"token": okta("dave"), "agent_id": "support-copilot", "tool": "crm.get_customer"}
	d.allow == false
	d.reasons == {"user dave is not allowed customers:read"}
}

test_agent_cannot_exceed_its_scope if {
	d := agents.decision with input as {"token": okta("erin"), "agent_id": "support-copilot", "tool": "iam.reset_mfa"}
	d.allow == false
	"agent support-copilot is not allowed users:manage" in d.reasons
}

test_high_risk_requires_approval if {
	d := agents.decision with input as {"token": okta("carol"), "agent_id": "finance-agent", "tool": "payments.create_transfer"}
	d.allow == false
	d.reasons == {"tool payments.create_transfer requires approval by another person"}
}

test_high_risk_with_other_approver_allowed if {
	d := agents.decision with input as {
		"token": okta("carol"), "agent_id": "finance-agent",
		"tool": "payments.create_transfer", "approval": {"approved_by": "bob"},
	}
	d.allow == true
}

test_self_approval_of_high_risk_tool_denied if {
	d := agents.decision with input as {
		"token": okta("carol"), "agent_id": "finance-agent",
		"tool": "payments.create_transfer", "approval": {"approved_by": "carol"},
	}
	d.allow == false
}

test_unknown_tool_denied if {
	d := agents.decision with input as {"token": okta("bob"), "agent_id": "support-copilot", "tool": "shell.exec"}
	d.allow == false
	d.reasons == {"unknown tool: shell.exec"}
}

test_unknown_agent_denied if {
	d := agents.decision with input as {"token": okta("bob"), "agent_id": "rogue-bot", "tool": "crm.get_customer"}
	d.allow == false
	"unknown agent: rogue-bot" in d.reasons
}

test_invalid_token_denied if {
	d := agents.decision with input as {"token": "not-a-jwt", "agent_id": "support-copilot", "tool": "crm.get_customer"}
	d.allow == false
	d.reasons == {"invalid or untrusted token"}
	d.effective_permissions == set()
}

test_effective_permissions_is_intersection if {
	d := agents.decision with input as {"token": okta("bob"), "agent_id": "support-copilot", "tool": "crm.get_customer"}
	d.effective_permissions == {"customers:read", "invoices:read"}
}

test_netiq_token_same_outcome if {
	d := agents.decision with input as {"token": netiq("dave"), "agent_id": "support-copilot", "tool": "crm.get_customer"}
	d.reasons == {"user dave is not allowed customers:read"}
}

# Fail closed on malformed input (missing fields).

test_missing_tool_denied if {
	d := agents.decision with input as {"token": okta("bob"), "agent_id": "support-copilot"}
	d.allow == false
	"missing tool" in d.reasons
}

test_missing_agent_id_denied if {
	d := agents.decision with input as {"token": okta("bob"), "tool": "crm.get_customer"}
	d.allow == false
	"missing agent_id" in d.reasons
}
