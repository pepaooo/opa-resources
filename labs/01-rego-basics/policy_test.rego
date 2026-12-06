package lab01.basics_test

import data.lab01.basics

test_engineers_set if {
	basics.engineers == {"alice", "dave"}
}

test_role_count if {
	basics.role_count.bob == 2
}

test_is_finance if {
	basics.is_finance("carol")
	not basics.is_finance("alice")
}

test_anyone_restricted_default_false if {
	not basics.anyone_restricted with data.org.users as {"x": {"department": "a", "roles": [], "clearance": 1, "employment": "employee"}}
}

test_anyone_restricted_true_with_org if {
	basics.anyone_restricted
}

test_greet_from_input if {
	basics.greeting == "hi alice (engineering)" with input as {"user": "alice"}
}
