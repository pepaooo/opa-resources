package lab08.rag_test

import data.fixtures
import data.lab08.rag
import data.tokens

documents := [
	{"id": "d1", "department": "engineering", "classification": "public"},
	{"id": "d2", "department": "finance", "classification": "internal"},
	{"id": "d3", "department": "finance", "classification": "confidential"},
	{"id": "d4", "department": "security", "classification": "restricted", "acl_groups": ["iam-admin"]},
	{"id": "d5", "department": "engineering", "classification": "internal", "acl_groups": ["finance-analyst"]},
	{"id": "d6", "department": "security"},
]

allowed_for(token) := ids if {
	ids := rag.allowed_ids with input as {"token": token, "documents": documents}
}

okta(u) := tokens.mint(fixtures.okta_claims(u))

test_dave_sees_public_and_own_department_internal if {
	allowed_for(okta("dave")) == {"d1", "d5"}
}

test_carol_sees_finance_up_to_her_clearance if {
	allowed_for(okta("carol")) == {"d1", "d2", "d3", "d5"}
}

test_erin_sees_restricted_security_doc if {
	allowed_for(okta("erin")) == {"d1", "d4"}
}

test_alice_does_not_see_finance if {
	allowed_for(okta("alice")) == {"d1", "d5"}
}

test_unclassified_document_never_allowed if {
	not "d6" in allowed_for(okta("erin"))
}

test_netiq_token_same_result if {
	allowed_for(tokens.mint(fixtures.netiq_claims("carol"))) == {"d1", "d2", "d3", "d5"}
}

test_invalid_token_sees_nothing if {
	allowed_for("not-a-jwt") == set()
}

test_doc_allowed_single_document if {
	rag.doc_allowed with input as {"token": okta("carol"), "document": documents[2]}
}
