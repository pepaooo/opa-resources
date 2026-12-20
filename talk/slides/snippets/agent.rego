# An AI agent acting for a user gets the INTERSECTION of both rights.
# Simplified from labs/07-ai-agent-tools (fictional data).
package slides.agent

agents := {"support-copilot": {"customers:read", "tickets:write"}}

users := {
	"bob": {"customers:read", "tickets:write", "payments:approve"},
	"dave": {"tickets:write"},
}

# region: agent-effective
# What the agent may do on THIS user's behalf
effective := agents[input.agent] & users[input.user]

default allow := false

allow if input.permission in effective

# endregion
