package slides.agent_test

import data.slides.agent

test_bob_via_copilot_reads_customers if {
	agent.allow with input as {"user": "bob", "agent": "support-copilot", "permission": "customers:read"}
}

test_dave_via_copilot_cannot_read_customers if {
	not agent.allow with input as {"user": "dave", "agent": "support-copilot", "permission": "customers:read"}
}

test_agent_limits_bob if {
	not agent.allow with input as {"user": "bob", "agent": "support-copilot", "permission": "payments:approve"}
}
