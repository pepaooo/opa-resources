package lab03.abac_test

import data.lab03.abac

req(user, classification, hour, managed) := {
	"user": user,
	"action": "read",
	"resource": {"department": "engineering", "classification": classification},
	"context": {"hour": hour, "device_managed": managed},
}

test_alice_managed_device_business_hours if {
	abac.allow with input as req("alice", "internal", 10, true)
}

test_unmanaged_device_denied if {
	not abac.allow with input as req("alice", "internal", 10, false)
}

test_contractor_after_hours_denied if {
	not abac.allow with input as req("dave", "internal", 20, true)
}

test_contractor_business_hours_allowed if {
	abac.allow with input as req("dave", "internal", 10, true)
}

test_employee_after_hours_allowed if {
	abac.allow with input as req("alice", "internal", 20, true)
}

test_clearance_too_low_denied if {
	not abac.allow with input as req("alice", "restricted", 10, true)
}

test_other_department_denied if {
	not abac.allow with input as req("carol", "internal", 10, true)
}

test_other_action_denied if {
	not abac.allow with input as object.union(req("alice", "internal", 10, true), {"action": "delete"})
}
