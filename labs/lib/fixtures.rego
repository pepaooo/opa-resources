# Simulated token claims for the fictional Ardent users.
#
# The two shapes are ILLUSTRATIVE, not exact vendor formats:
#   - "Okta-style": flat group names in `groups`, department in a custom `dept` claim.
#   - "NetIQ-style" (OpenText Access Manager): LDAP-style DNs in `roles`,
#     department in `department`, subject is a DN.
# The point is that two providers describe the same person differently.
package fixtures

import data.org
import data.tokens

# Far-future expiry (2100-01-01) so committed demo tokens never expire.
far_future := 4102444800

okta_claims(username) := {
	"iss": tokens.okta_issuer,
	"aud": tokens.audience,
	"sub": sprintf("%s@ardent.example", [username]),
	"groups": org.users[username].roles,
	"dept": org.users[username].department,
	"exp": far_future,
}

netiq_claims(username) := {
	"iss": tokens.netiq_issuer,
	"aud": tokens.audience,
	"sub": sprintf("cn=%s,ou=users,o=ardent", [username]),
	"mail": sprintf("%s@ardent.example", [username]),
	"roles": [sprintf("cn=%s,ou=roles,o=ardent", [r]) | some r in org.users[username].roles],
	"department": org.users[username].department,
	"exp": far_future,
}
