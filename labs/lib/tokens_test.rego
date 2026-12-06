package tokens_test

import data.fixtures
import data.tokens

test_mint_then_verify_roundtrip if {
	tokens.verify(tokens.mint(fixtures.okta_claims("carol"))).sub == "carol@ardent.example"
}

test_netiq_token_verifies if {
	tokens.verify(tokens.mint(fixtures.netiq_claims("carol"))).sub == "cn=carol,ou=users,o=ardent"
}

test_wrong_key_rejected if {
	t := io.jwt.encode_sign(
		{"typ": "JWT", "alg": "HS256"},
		fixtures.okta_claims("carol"),
		{"kty": "oct", "k": base64url.encode_no_pad("attacker-key")},
	)
	not tokens.verify(t)
}

test_expired_rejected if {
	not tokens.verify(tokens.mint(object.union(fixtures.okta_claims("carol"), {"exp": 946684800})))
}

test_wrong_audience_rejected if {
	not tokens.verify(tokens.mint(object.union(fixtures.okta_claims("carol"), {"aud": "api://other"})))
}

test_untrusted_issuer_rejected if {
	not tokens.verify(tokens.mint(object.union(fixtures.okta_claims("carol"), {"iss": "https://evil.example"})))
}

test_netiq_claims_shape if {
	fixtures.netiq_claims("bob").roles == ["cn=finance-analyst,ou=roles,o=ardent", "cn=payments-approver,ou=roles,o=ardent"]
}
