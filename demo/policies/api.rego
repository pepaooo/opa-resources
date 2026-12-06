# Demo API policy: the decision the demo app asks for on every business request.
#
# Input (built by demo/app/app.py): {"method": "GET", "path": "/invoices/42", "token": "<JWT>"}
package demo.api

import data.identity
import data.org

user := identity.from_token(input.token)

default username := ""

username := user.username

# Which permission each route needs.
needed := "invoices:read" if {
	input.method == "GET"
	regex.match(`^/invoices/[^/]+$`, input.path)
}

needed := "payments:create" if {
	input.method == "POST"
	input.path == "/payments"
}

reasons contains "invalid or untrusted token" if not user

reasons contains "missing method or path" if not is_string(object.get(input, "method", null))

reasons contains "missing method or path" if not is_string(object.get(input, "path", null))

reasons contains sprintf("no policy for %s %s", [input.method, input.path]) if {
	user
	not needed
}

reasons contains sprintf("user %s is not allowed %s", [user.username, needed]) if {
	not needed in org.permissions_for_roles(user.roles)
}

# Allow is POSITIVE: a valid user, a mapped route, and no reasons to deny.
default allow := false

allow if {
	user
	needed
	count(reasons) == 0
}

decision := {
	"allow": allow,
	"reasons": reasons,
	"user": username,
}
