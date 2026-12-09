# Lab 03: Attribute-based access control (ABAC)

**Concept:** decide from **attributes** of the subject (department, clearance,
employment type), the resource (department, classification) and the
environment (time, device posture). Roles are optional.

**Why it matters for IAM:** attributes already exist in the directory and IdP
(department, employee type, manager, ...). ABAC uses them directly instead of
creating a role for every combination. That's the same idea as a Zero Trust
"conditional access" rule, but expressed as testable code.

## The rule

Allow reading when **all** of these are true:

0. **The action is `read`:** any other action is denied. Without this line the
   policy would silently allow *every* action that passes the other checks, which is a
   classic real-world bug (`test_other_action_denied` guards it).
1. **Same department:** `user.department == resource.department`.
2. **Enough clearance:** `levels[classification] <= user.clearance`.
3. **Managed device:** `context.device_managed == true`.
4. **Working hours:** employees any time; contractors 08:00–17:59 only.

## Run it

```bash
opa test -v labs/lib labs/03-abac/policy.rego labs/03-abac/policy_test.rego
opa eval -f raw -d labs/lib -d labs/03-abac/policy.rego -i labs/03-abac/input.json 'data.lab03.abac.allow'
# false: dave is a contractor and input.json says hour 20
```

**Why was it denied?** Ask OPA to explain:

```bash
opa eval --explain=full -f pretty -d labs/lib -d labs/03-abac/policy.rego \
  -i labs/03-abac/input.json 'data.lab03.abac.allow' | grep Fail
```

## RBAC vs ABAC

| | RBAC (lab 02) | ABAC (this lab) |
|---|---|---|
| Decides on | role membership | any attribute: user, resource, context |
| Good for | coarse, stable access | fine-grained, contextual access |
| Risk | role explosion, no context | attribute quality: garbage in, garbage out |

In practice you combine them. Later labs use roles **and** attributes.

## Try changing it

1. In `input.json`, set `"hour": 10`. Now it's allowed.
2. Add a rule: `restricted` documents also need `"mfa": true` in `context`.
   Write the test first and watch it fail.
