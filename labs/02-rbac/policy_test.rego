package lab02.rbac_test

import data.lab02.rbac

test_bob_can_approve if {
	rbac.allow with input as {"user": "bob", "action": "payments:approve"}
}

test_alice_cannot_approve if {
	not rbac.allow with input as {"user": "alice", "action": "payments:approve"}
}

test_unknown_user_denied if {
	not rbac.allow with input as {"user": "mallory", "action": "repo:read"}
}

test_alice_can_write_repo if {
	rbac.allow with input as {"user": "alice", "action": "repo:write"}
}
