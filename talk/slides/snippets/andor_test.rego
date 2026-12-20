package slides.andor_test

import data.slides.andor

test_admin_without_mfa_denied if {
	not andor.allow with input as {"role": "admin", "mfa": false}
}

test_auditor_without_mfa_allowed if {
	andor.allow with input as {"role": "auditor", "mfa": false}
}

test_admin_with_mfa_allowed if {
	andor.allow with input as {"role": "admin", "mfa": true}
}
