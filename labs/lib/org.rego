# The fictional organization "Ardent" shared by every lab and the demo.
#
# In real life this information lives in your identity provider or IGA tool
# (OpenText Identity Manager, Okta, ...). Here it's plain Rego data so the
# labs run offline. All people and data are made up.
package org

# username -> attributes
users := {
	"alice": {"department": "engineering", "roles": ["engineer"], "clearance": 2, "employment": "employee"},
	"bob": {"department": "finance", "roles": ["finance-analyst", "payments-approver"], "clearance": 3, "employment": "employee"},
	"carol": {"department": "finance", "roles": ["finance-analyst", "payments-creator"], "clearance": 2, "employment": "employee"},
	"dave": {"department": "engineering", "roles": ["engineer"], "clearance": 1, "employment": "contractor"},
	"erin": {"department": "security", "roles": ["iam-admin"], "clearance": 4, "employment": "employee"},
	# frank deliberately holds a toxic combination (see lab 06)
	"frank": {"department": "finance", "roles": ["payments-creator", "payments-approver"], "clearance": 2, "employment": "employee"},
}

# role -> permissions it grants
role_permissions := {
	"engineer": ["repo:read", "repo:write", "tickets:read"],
	"finance-analyst": ["invoices:read", "customers:read"],
	"payments-creator": ["payments:create", "invoices:read"],
	"payments-approver": ["payments:approve", "invoices:read"],
	"iam-admin": ["users:read", "users:manage", "audit:read"],
}

# role pairs no single person should hold (separation of duties)
toxic_pairs := [["payments-creator", "payments-approver"]]

# All permissions granted by a collection of roles. Unknown roles grant nothing.
permissions_for_roles(roles) := {p |
	some r in roles
	some p in role_permissions[r]
}

# All permissions of a user. Unknown users get the empty set.
user_permissions(username) := permissions_for_roles(object.get(users, [username, "roles"], []))
