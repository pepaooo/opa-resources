package slides.anatomy_test

import data.slides.anatomy

test_own_salary if {
	anatomy.allow with input as {"method": "GET", "path": ["salary", "bob"], "user": "bob"}
}

test_default_false if {
	anatomy.allow == false with input as {"method": "GET", "path": ["salary", "bob"], "user": "alice"}
}
