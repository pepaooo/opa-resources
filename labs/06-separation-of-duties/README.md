# Lab 06: Separation of duties

**Concept:** no single person should be able to complete a sensitive process
end to end, for example both *create* and *approve* a payment.

**Why it matters for IAM:** SoD shows up in two places your team already knows:

| Where | Question | In this lab |
|---|---|---|
| **Runtime** (the application) | "May *this* person approve *this* request right now?" | `decision` |
| **Governance** (access reviews, IGA such as OpenText Identity Governance) | "Who *holds* a toxic combination of roles?" | `toxic_assignments` |

The same policy language covers both, with the same tests and the same review process.

## Rules

- You can't approve your own request.
- You need the `payments:approve` permission.
- Amounts over 10,000 need clearance 3 or higher.
- The toxic pair `payments-creator` + `payments-approver` is reported for review.
  In the fictional org, **frank** holds both, on purpose.

## Run it

```bash
opa test -v labs/lib labs/06-separation-of-duties
```

Runtime decision. frank tries to approve his own payment:

```bash
opa eval -f pretty -d labs/lib -d labs/06-separation-of-duties/policy.rego \
  'data.lab06.sod.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("frank")), "request": {"id": "PAY-1001", "created_by": "frank", "amount": 5000}}'
# allow: false, reasons: ["cannot approve your own request"]
```

Access-review report:

```bash
opa eval -f pretty -d labs/lib -d labs/06-separation-of-duties/policy.rego 'data.lab06.sod.toxic_assignments'
```

## What to notice

frank *has* the approve permission, so a pure role check (RBAC) would let him
approve his own payment. SoD needs **context**: who created the request. That's
where policy-as-code beats static role assignments.

## Try changing it

Add a second toxic pair to `labs/lib/org.rego`: `["iam-admin", "payments-approver"]`.
Then give erin the `payments-approver` role and run the report again.
