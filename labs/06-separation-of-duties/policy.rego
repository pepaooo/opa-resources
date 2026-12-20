# Lab 06: separation of duties (SoD), two ways.
#
# 1. At transaction time: may this person approve this payment request?
#    Input: {"token": "<approver's JWT>", "request": {"id", "created_by", "amount"}}
#    -> decision: {"allow": bool, "reasons": set}
#
# 2. At access-review time: who holds a toxic combination of roles?
#    -> toxic_assignments (no input needed; reads the org data)
package lab06.sod

import data.identity
import data.org

large_amount := 10000

user := identity.from_token(input.token)

reasons contains "invalid or untrusted token" if not user

# Validate the input shape. A missing or misspelled field must never
# silently skip a check (fail closed).
reasons contains "request.created_by must be a string" if not is_string(object.get(input, ["request", "created_by"], null))

reasons contains "request.amount must be a number" if not is_number(object.get(input, ["request", "amount"], null))

reasons contains sprintf("user %s is not in the org directory", [user.username]) if {
	not org.users[user.username]
}

# region: sod-self-approval
reasons contains "cannot approve your own request" if {
	input.request.created_by == user.username
}

# endregion

reasons contains sprintf("user %s lacks payments:approve", [user.username]) if {
	not "payments:approve" in org.permissions_for_roles(user.roles)
}

reasons contains sprintf("amount %d requires clearance 3", [input.request.amount]) if {
	input.request.amount > large_amount
	org.users[user.username].clearance < 3
}

# Allow is POSITIVE: it needs a valid user, a well-formed request, and no
# reasons to deny. "No reasons" on its own is not enough, because a reason
# whose inputs are missing is simply undefined.
default allow := false

allow if {
	org.users[user.username]
	is_string(input.request.created_by)
	is_number(input.request.amount)
	count(reasons) == 0
}

decision := {"allow": allow, "reasons": reasons}

# Access-review report: every user holding both roles of a toxic pair.
toxic_assignments contains {"user": name, "roles": pair} if {
	some name, u in org.users
	some pair in org.toxic_pairs
	every role in pair {
		role in u.roles
	}
}
