# Lab 01: Rego basics, using the fictional org in labs/lib/org.rego.
# Every rule below is a named value OPA computes from data (and input).
package lab01.basics

import data.org

# 1. A partial SET rule: one entry per way the body can succeed.
#    "every username u such that u's department is engineering"
engineers contains u if {
	some u, user in org.users
	user.department == "engineering"
}

# 2. A partial OBJECT rule: username -> how many roles they hold.
role_count[u] := count(user.roles) if {
	some u, user in org.users
}

# 3. A FUNCTION: called with an argument, like is_finance("carol").
# region: basics-function
is_finance(u) if org.users[u].department == "finance"

# endregion

# 4. DEFAULT + boolean rule. Without the default, the rule would be
#    *undefined* (not false) when nobody matches. Defaults make "no" explicit.
default anyone_restricted := false

anyone_restricted if {
	some user in org.users
	user.clearance >= 3
}

# 5. A COMPREHENSION builds a value inline (here: sorted list of finance people).
finance_people := sort([u | some u, user in org.users; user.department == "finance"])

# 6. Using INPUT: the request sent to OPA.
greeting := sprintf("hi %s (%s)", [input.user, org.users[input.user].department])
