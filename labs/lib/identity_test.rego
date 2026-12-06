package identity_test

import data.fixtures
import data.identity
import data.org
import data.tokens

test_both_providers_normalize_identically if {
	every u, _ in org.users {
		object.remove(identity.normalize(fixtures.okta_claims(u)), ["source"]) == object.remove(identity.normalize(fixtures.netiq_claims(u)), ["source"])
	}
}

test_netiq_bob_normalized if {
	identity.normalize(fixtures.netiq_claims("bob")) == {
		"username": "bob",
		"roles": {"finance-analyst", "payments-approver"},
		"department": "finance",
		"source": "netiq",
	}
}

test_okta_bob_normalized if {
	identity.normalize(fixtures.okta_claims("bob")).source == "okta"
}

test_missing_groups_claim_gives_no_roles if {
	identity.normalize(object.remove(fixtures.okta_claims("alice"), ["groups"])).roles == set()
}

test_from_token_rejects_invalid if {
	not identity.from_token("not-a-jwt")
}

test_from_token_accepts_valid if {
	identity.from_token(tokens.mint(fixtures.netiq_claims("erin"))).username == "erin"
}
