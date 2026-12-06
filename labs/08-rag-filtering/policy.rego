# Lab 08: which documents may an AI assistant retrieve for this user?
#
# Input (post-retrieval filtering, the main lab):
#   {"token": "<JWT>", "documents": [{"id", "department", "classification", "acl_groups"?}, ...]}
#   -> allowed_ids: the subset the assistant may put in the prompt
#
# Input (single document, used for partial evaluation):
#   {"token": "<JWT>", "document": {...}}  -> doc_allowed
package lab08.rag

import data.identity
import data.org

levels := {"public": 0, "internal": 1, "confidential": 2, "restricted": 3}

user := identity.from_token(input.token)

allowed_ids contains doc.id if {
	some doc in input.documents
	allowed(doc, user)
}

doc_allowed if allowed(input.document, user)

# A document is allowed when the user's clearance covers its classification
# AND it is public, from the user's department, or shared with one of their roles.
# A missing or unknown classification has no level, so it is never allowed.
allowed(doc, u) if {
	levels[doc.classification] <= org.users[u.username].clearance
	relevant(doc, u)
}

relevant(doc, _) if doc.classification == "public"

relevant(doc, u) if doc.department == u.department

relevant(doc, u) if {
	some g in doc.acl_groups
	g in u.roles
}
