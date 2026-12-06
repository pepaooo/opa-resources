package lab05.neutral_test

import data.fixtures
import data.lab05.neutral
import data.org
import data.tokens

allow_for(claims, action) := decision if {
	decision := neutral.allow with input as {"token": tokens.mint(claims), "action": action}
}

test_same_decision_for_both_providers if {
	every u, _ in org.users {
		every a in ["repo:write", "invoices:read", "payments:approve", "users:manage"] {
			allow_for(fixtures.okta_claims(u), a) == allow_for(fixtures.netiq_claims(u), a)
		}
	}
}

test_netiq_bob_can_approve if {
	neutral.allow with input as {"token": tokens.mint(fixtures.netiq_claims("bob")), "action": "payments:approve"}
}

test_okta_bob_can_approve if {
	neutral.allow with input as {"token": tokens.mint(fixtures.okta_claims("bob")), "action": "payments:approve"}
}

test_okta_dave_cannot_manage_users if {
	not neutral.allow with input as {"token": tokens.mint(fixtures.okta_claims("dave")), "action": "users:manage"}
}
