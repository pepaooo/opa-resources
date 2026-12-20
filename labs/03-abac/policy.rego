# Lab 03: attribute-based access control (ABAC).
#
# Input:
#   {
#     "user": "dave",
#     "action": "read",
#     "resource": {"department": "engineering", "classification": "internal"},
#     "context": {"hour": 10, "device_managed": true}
#   }
#
# The time comes from the input (not the clock) so tests are deterministic.
# A real PEP would send the current hour.
package lab03.abac

import data.org

levels := {"public": 0, "internal": 1, "confidential": 2, "restricted": 3}

user := org.users[input.user]

# region: abac-allow
default allow := false

allow if {
	# this policy only covers reading; any other action is denied
	input.action == "read"

	# subject attribute vs resource attribute
	user.department == input.resource.department
	levels[input.resource.classification] <= user.clearance

	# environment attribute
	input.context.device_managed == true
	within_working_hours
}

# endregion

# region: abac-hours
# Employees: any time. Contractors: 08:00-17:59 only.
within_working_hours if user.employment == "employee"

within_working_hours if {
	user.employment == "contractor"
	input.context.hour >= 8
	input.context.hour < 18
}

# endregion
