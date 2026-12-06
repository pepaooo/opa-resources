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

reasons contains "cannot approve your own request" if {
	input.request.created_by == user.username
}

reasons contains sprintf("user %s lacks payments:approve", [user.username]) if {
	not "payments:approve" in org.permissions_for_roles(user.roles)
}

reasons contains sprintf("amount %d requires clearance 3", [input.request.amount]) if {
	input.request.amount > large_amount
	org.users[user.username].clearance < 3
}

decision := {"allow": count(reasons) == 0, "reasons": reasons}

# Access-review report: every user holding both roles of a toxic pair.
toxic_assignments contains {"user": name, "roles": pair} if {
	some name, u in org.users
	some pair in org.toxic_pairs
	every role in pair {
		role in u.roles
	}
}
