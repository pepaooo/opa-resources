# Lab 04: decide from the claims inside a signed token.
#
# Input: {"token": "<JWT>", "action": "invoices:read"}
package lab04.jwt

import data.org
import data.tokens

default allow := false

# Allow when the token is genuine (signature, expiry, audience, issuer) and
# the groups it carries grant the requested action.
# region: jwt-allow
allow if {
	claims := tokens.verify(input.token)
	input.action in org.permissions_for_roles(claims.groups)
}

# endregion
