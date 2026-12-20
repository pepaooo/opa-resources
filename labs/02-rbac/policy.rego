# Lab 02: role-based access control (RBAC).
# Input: {"user": "bob", "action": "payments:approve"}
#
# user -> roles -> permissions, all from labs/lib/org.rego.
package lab02.rbac

import data.org

# region: rbac-allow
default allow := false

allow if input.action in org.user_permissions(input.user)

# endregion
