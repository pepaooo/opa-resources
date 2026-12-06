# Lab 05: one policy, any identity provider.
#
# Input: {"token": "<Okta-style or NetIQ-style JWT>", "action": "payments:approve"}
#
# Compare with lab 04: the only change is `identity.from_token` instead of
# reading `claims.groups` directly. The policy never sees vendor claim shapes.
package lab05.neutral

import data.identity
import data.org

default allow := false

allow if {
	user := identity.from_token(input.token)
	input.action in org.permissions_for_roles(user.roles)
}
