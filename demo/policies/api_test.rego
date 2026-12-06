package demo.api_test

import data.demo.api
import data.fixtures
import data.tokens

req(method, path, token) := d if {
	d := api.decision with input as {"method": method, "path": path, "token": token}
}

test_okta_carol_reads_invoice if {
	req("GET", "/invoices/42", tokens.mint(fixtures.okta_claims("carol"))).allow == true
}

test_netiq_carol_reads_invoice if {
	req("GET", "/invoices/42", tokens.mint(fixtures.netiq_claims("carol"))).allow == true
}

test_alice_cannot_read_invoice if {
	req("GET", "/invoices/42", tokens.mint(fixtures.okta_claims("alice"))).reasons == {"user alice is not allowed invoices:read"}
}

test_carol_creates_payment if {
	req("POST", "/payments", tokens.mint(fixtures.okta_claims("carol"))).allow == true
}

test_empty_token_denied if {
	req("GET", "/invoices/42", "").reasons == {"invalid or untrusted token"}
}

test_unmapped_route_denied if {
	req("DELETE", "/invoices/42", tokens.mint(fixtures.okta_claims("erin"))).reasons == {"no policy for DELETE /invoices/42"}
}

test_missing_path_denied if {
	d := api.decision with input as {"method": "GET", "token": tokens.mint(fixtures.okta_claims("carol"))}
	d.allow == false
	"missing method or path" in d.reasons
}

test_missing_method_denied if {
	d := api.decision with input as {"path": "/invoices/42", "token": tokens.mint(fixtures.okta_claims("carol"))}
	d.allow == false
}
