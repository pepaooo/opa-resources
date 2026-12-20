# region: anatomy
package slides.anatomy

default allow := false

allow if {
	input.method == "GET"
	input.path == ["salary", input.user]
}

# endregion
