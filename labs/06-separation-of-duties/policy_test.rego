package lab06.sod_test

import data.fixtures
import data.lab06.sod
import data.tokens

approve(approver, created_by, amount) := d if {
	d := sod.decision with input as {
		"token": tokens.mint(fixtures.okta_claims(approver)),
		"request": {"id": "PAY-1001", "created_by": created_by, "amount": amount},
	}
}

test_bob_approves_carols_payment if {
	approve("bob", "carol", 5000).allow == true
}

test_cannot_approve_own_request if {
	d := approve("frank", "frank", 5000)
	d.allow == false
	d.reasons == {"cannot approve your own request"}
}

test_carol_cannot_approve_own_and_lacks_permission if {
	d := approve("carol", "carol", 5000)
	"cannot approve your own request" in d.reasons
	"user carol lacks payments:approve" in d.reasons
}

test_bob_can_approve_large_amount if {
	approve("bob", "carol", 20000).allow == true
}

test_large_amount_needs_clearance if {
	approve("frank", "carol", 20000).reasons == {"amount 20000 requires clearance 3"}
}

test_invalid_token_denied if {
	d := sod.decision with input as {"token": "not-a-jwt", "request": {"id": "PAY-1", "created_by": "carol", "amount": 1}}
	d.allow == false
}

test_toxic_assignments_report if {
	sod.toxic_assignments == {{"user": "frank", "roles": ["payments-creator", "payments-approver"]}}
}

# Fail closed on malformed input (missing or misspelled fields).

bob_token := tokens.mint(fixtures.okta_claims("bob"))

test_missing_request_denied if {
	d := sod.decision with input as {"token": bob_token}
	d.allow == false
	"request.created_by must be a string" in d.reasons
}

test_misspelled_created_by_denied if {
	d := sod.decision with input as {"token": bob_token, "request": {"createdBy": "bob", "amount": 5000}}
	d.allow == false
}

test_non_numeric_amount_denied if {
	d := sod.decision with input as {"token": bob_token, "request": {"created_by": "carol", "amount": "5000"}}
	d.allow == false
	"request.amount must be a number" in d.reasons
}

test_user_not_in_directory_denied if {
	t := tokens.mint(object.union(fixtures.okta_claims("bob"), {"sub": "mallory@ardent.example"}))
	d := sod.decision with input as {"token": t, "request": {"created_by": "carol", "amount": 5000}}
	d.allow == false
}
