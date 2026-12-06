package lab04.jwt_test

import data.fixtures
import data.lab04.jwt
import data.tokens

carol := fixtures.okta_claims("carol")

test_carol_can_read_invoices if {
	jwt.allow with input as {"token": tokens.mint(carol), "action": "invoices:read"}
}

test_carol_cannot_approve_payments if {
	not jwt.allow with input as {"token": tokens.mint(carol), "action": "payments:approve"}
}

test_expired_token_denied if {
	not jwt.allow with input as {
		"token": tokens.mint(object.union(carol, {"exp": 946684800})),
		"action": "invoices:read",
	}
}

test_tampered_token_denied if {
	t := io.jwt.encode_sign({"typ": "JWT", "alg": "HS256"}, carol, {"kty": "oct", "k": base64url.encode_no_pad("attacker-key")})
	not jwt.allow with input as {"token": t, "action": "invoices:read"}
}

test_untrusted_issuer_denied if {
	not jwt.allow with input as {
		"token": tokens.mint(object.union(carol, {"iss": "https://evil.example"})),
		"action": "invoices:read",
	}
}

test_garbage_token_denied if {
	not jwt.allow with input as {"token": "not-a-jwt", "action": "invoices:read"}
}
