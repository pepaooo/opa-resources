# Lab 08: Document filtering for AI retrieval (RAG)

**Concept:** an AI assistant answers questions using documents it retrieves
from a search index (Retrieval-Augmented Generation, RAG). If retrieval
ignores permissions, the assistant can quote a document the user was never
allowed to open. OPA decides, per user, which documents may be used.

**Why it matters for IAM:** the source systems' access controls (SharePoint,
file shares, DMS) usually **don't travel** into the vector index. The AI layer
then becomes an access-control bypass. That makes it an IAM problem, not just an AI problem.

## The rule

A document is allowed when **both** are true:

1. **Clearance:** the user's clearance ≥ the document's classification level
   (`public 0 < internal 1 < confidential 2 < restricted 3`).
2. **Need to know:** the document is public, **or** it belongs to the user's
   department, **or** it is shared with one of the user's roles (`acl_groups`).

A document with a missing or unknown classification is **never** returned, even to the highest clearance.
That's fail closed.

## Run it

```bash
opa test -v labs/lib labs/08-rag-filtering
```

Filter a batch of retrieved documents for a user:

```bash
opa eval -f pretty -d labs/lib -d labs/08-rag-filtering/policy.rego \
  'data.lab08.rag.allowed_ids with input as {
     "token": data.tokens.mint(data.fixtures.okta_claims("carol")),
     "documents": [
       {"id": "d1", "department": "engineering", "classification": "public"},
       {"id": "d3", "department": "finance", "classification": "confidential"},
       {"id": "d4", "department": "security", "classification": "restricted", "acl_groups": ["iam-admin"]}
     ]}'
# ["d1", "d3"]
```

## Two ways to apply it, and what this lab does

| | Post-retrieval filter (this lab's main demo) | Pre-retrieval filter (partial evaluation) |
|---|---|---|
| How | Search returns top-N docs → OPA drops the ones the user can't see | OPA turns the policy into a **query filter** → the search only looks at allowed docs |
| Pros | Simple; works with any search engine | No wasted results; scales to large indexes |
| Cons | You may end up with fewer than N docs | Needs translating OPA's output into the search engine's filter syntax |

**Be precise in the talk:** the main demo filters *after* retrieval.
Production systems usually push the filter *into* the search.

### Preview: partial evaluation

Ask OPA: *"for carol, what must be true about a document for it to be allowed?"*
The document is left **unknown**:

```bash
opa eval --partial --unknowns input.document -d labs/lib -d labs/08-rag-filtering/policy.rego -f source \
  'data.lab08.rag.allowed(input.document, data.identity.normalize(data.fixtures.okta_claims("carol")))'
```

The result (saved in `partial-expected.txt`) is a set of OR'ed conditions on
`input.document.classification`, `department` and `acl_groups`, with carol's
values already filled in. That is effectively a `WHERE` clause. A
real system translates it into the vector store's metadata filter.

> Why `normalize(claims)` and not the token? JWT verification depends on the
> clock, so OPA won't pre-evaluate it during partial evaluation. In a real
> system, the app verifies the token first and then asks for the filter for
> that known identity.

## Try changing it

Change d3 to `"classification": "restricted"` in the eval command above, and
run it for carol and then for bob (`okta_claims("bob")`). carol (clearance 2)
loses it. bob (clearance 3) keeps it, because restricted is level 3 and 3 ≤ 3.
Now **one person** in finance can read a finance document. That's a good conversation
starter about over-classification: it silently shrinks who can do their job.
