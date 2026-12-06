# Signing and verifying the simulated JWTs.
#
# Real identity providers sign with private keys and publish public keys
# (JWKS). To stay offline, the labs use one shared HMAC secret instead.
package tokens

# TEST-ONLY: this secret is public on purpose. Never use it for anything real.
secret := "TEST-ONLY-ardent-demo-signing-key-do-not-use"

audience := "api://ardent"

okta_issuer := "https://ardent.okta.example/oauth2/default"

netiq_issuer := "https://nam.ardent.example/nidp/oauth/nam"

trusted_issuers := {okta_issuer, netiq_issuer}

# Create a signed HS256 token from a claims object.
mint(claims) := io.jwt.encode_sign(
	{"typ": "JWT", "alg": "HS256"},
	claims,
	{"kty": "oct", "k": base64url.encode_no_pad(secret)},
)

# The token's claims, or undefined when the signature, expiry, audience or
# issuer is wrong. Callers treat "undefined" as "not authenticated".
verify(token) := claims if {
	[valid, _, claims] := io.jwt.decode_verify(token, {"secret": secret, "aud": audience})
	valid
	claims.iss in trusted_issuers
}
