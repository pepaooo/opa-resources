# Quiz: lines inside a rule are AND; rules with the same name are OR.
package slides.andor

default allow := false

allow if {
	input.role == "admin"
	input.mfa == true
}

allow if input.role == "auditor"
