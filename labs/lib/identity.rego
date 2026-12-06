# Vendor-neutral identity.
#
# This is the ONLY file that knows how each identity provider shapes its
# claims. Every policy works with the normalized identity below, so swapping
# or adding a provider means changing this file, not the policies.
#
# Normalized identity:
#   {"username": "bob", "roles": {"finance-analyst", ...}, "department": "finance", "source": "okta"}
package identity

import data.tokens

# Okta-style: flat group names, department in a custom `dept` claim.
normalize(c) := {
	"username": split(c.sub, "@")[0],
	"roles": {g | some g in object.get(c, "groups", [])},
	"department": object.get(c, "dept", ""),
	"source": "okta",
} if {
	c.iss == tokens.okta_issuer
}

# NetIQ-style: DNs like "cn=payments-approver,ou=roles,o=ardent".
normalize(c) := {
	"username": cn(c.sub),
	"roles": {cn(dn) | some dn in object.get(c, "roles", [])},
	"department": object.get(c, "department", ""),
	"source": "netiq",
} if {
	c.iss == tokens.netiq_issuer
}

# "cn=bob,ou=users,o=ardent" -> "bob"
cn(dn) := trim_prefix(split(dn, ",")[0], "cn=")

# Verify a token and normalize it. Undefined if the token is invalid.
from_token(token) := normalize(tokens.verify(token))
