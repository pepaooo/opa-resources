# Lab 02: Role-based access control (RBAC)

**Concept:** user → roles → permissions. Allow when the requested action is one of the
user's permissions.

**Why it matters for IAM:** this is the model most IAM programs start from. Role
definitions often live in the IGA (for example OpenText Identity Governance) and
reach apps as groups. Writing the role → permission mapping as policy makes it
**visible and reviewable**, instead of buried in each app.

## Files

- `policy.rego`: a single `allow` rule. The mapping is `role_permissions` in
  [`labs/lib/org.rego`](../lib/org.rego).
- `policy_test.rego`: allowed, denied and unknown-user cases.
- `input.json`: `{"user": "bob", "action": "payments:approve"}`.

## Run it

```bash
opa test -v labs/lib labs/02-rbac/policy.rego labs/02-rbac/policy_test.rego
opa eval -f raw -d labs/lib -d labs/02-rbac/policy.rego -i labs/02-rbac/input.json 'data.lab02.rbac.allow'
# true

# which permissions does each user end up with?
opa eval -f pretty -d labs/lib '{u: data.org.user_permissions(u) | some u, _ in data.org.users}'
```

## Limits of RBAC, and why the next labs exist

- **No context.** frank holds `payments-approver`, so RBAC lets him approve his
  *own* payment. Lab 06 fixes that.
- **Role explosion.** "Finance analyst, EU, contractor, managed device…" turns into
  hundreds of roles. Lab 03 uses attributes instead.

## Try changing it

Give `engineer` the `invoices:read` permission in `labs/lib/org.rego`, then run
`scripts/test.sh`. Do any tests in *other* labs break? That's the blast
radius of a role change, caught by tests before it reaches production.
