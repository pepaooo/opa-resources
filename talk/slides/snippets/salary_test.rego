package slides.salary_test

import data.slides.salary

managers := {"bob": ["alice", "fred"], "alice": ["fred"]}

req(method, user) := {"method": method, "path": ["salary", "bob"], "user": user}

test_own_salary if {
	salary.allow with input as req("GET", "bob") with data.managers as managers
}

test_manager if {
	salary.allow with input as req("GET", "alice") with data.managers as managers
}

test_peer_denied if {
	not salary.allow with input as req("GET", "dave") with data.managers as managers
}

test_post_denied if {
	not salary.allow with input as req("POST", "bob") with data.managers as managers
}

test_other_path_denied if {
	not salary.allow with input as {"method": "GET", "path": ["bonus", "bob"], "user": "alice"}
		with data.managers as managers
}

test_alice_is_manager if {
	salary.is_manager with input as {"user": "alice"} with data.managers as managers
}

test_bob_is_not_manager if {
	not salary.is_manager with input as {"user": "bob"} with data.managers as managers
}
