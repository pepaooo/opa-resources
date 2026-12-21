# The reference deck's salary example, in modern (OPA 1.x) Rego.
# "Employees can read their own salary and the salary of anyone they manage."
package slides.salary

# region: salary-full
default allow := false

# region: salary-own
# Employees can read their own salary...
allow if {
	input.method == "GET"
	input.path == ["salary", input.user]
}

# endregion

# region: salary-managers
# ...and the salary of anyone they manage.
allow if {
	input.method == "GET"
	input.path[0] == "salary"
	employee := input.path[1]
	input.user in data.managers[employee]
}

# endregion
# endregion

# region: salary-is-manager
# Does the caller manage anyone?
is_manager if {
	some employee, managers in data.managers
	input.user in managers
}

# endregion
