package org_test

import data.org

test_bob_permissions if {
	org.user_permissions("bob") == {"invoices:read", "customers:read", "payments:approve"}
}

test_unknown_user_has_no_permissions if {
	org.user_permissions("mallory") == set()
}
