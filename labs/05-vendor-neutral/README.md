# Lab 05: One policy, any identity provider

**Concept:** separate *"who is this?"* (the identity provider's job) from
*"may they do this?"* (OPA's job), and put a thin **normalization layer**
between them.

**Why it matters for IAM:** the team works with OpenText (NetIQ) today, is
starting with Okta, and wants to stay open to change. If authorization rules
are written against one vendor's token format, changing vendors means
rewriting them. Here, they don't change at all.

```
 OpenText / NetIQ ──► token (DNs in "roles", "department")  ─┐
                                                             ├─► identity.normalize ─► {username, roles, department} ─► policy ─► allow / deny
 Okta ──────────────► token (names in "groups", "dept")     ─┘     (labs/lib/identity.rego)                             (this lab)
```

> The two token shapes are **simulated and illustrative**. They show that
> vendors describe the same person differently; they are not exact copies of
> either product's format.

## Files

- `policy.rego`: same rule as lab 04, but reads the normalized identity.
- `policy_test.rego`: proves **every user × several actions** gets the same decision from both token shapes.
- `labs/lib/identity.rego`: the only file that knows vendor claim shapes.

## Run it

```bash
opa test -v labs/lib labs/05-vendor-neutral
```

The same question asked with each provider's token:

```bash
for p in okta netiq; do
  opa eval -f raw -d labs/lib -d labs/05-vendor-neutral/policy.rego \
    "data.lab05.neutral.allow with input as {\"token\": data.tokens.mint(data.fixtures.${p}_claims(\"bob\")), \"action\": \"payments:approve\"}"
done
# true
# true
```

See how differently the two tokens describe bob:

```bash
opa eval -f pretty -d labs/lib '[data.fixtures.okta_claims("bob"), data.fixtures.netiq_claims("bob")]'
opa eval -f pretty -d labs/lib '[data.identity.normalize(data.fixtures.okta_claims("bob")), data.identity.normalize(data.fixtures.netiq_claims("bob"))]'
```

## Try changing it

Add a third, made-up provider: copy one `normalize(c) := {...} if {...}` block in
`labs/lib/identity.rego` and give it a new issuer, for example
`https://login.ardent.example`, with roles in a claim called `entitlements`.
Then add that issuer to `trusted_issuers` in `tokens.rego`.
**`policy.rego` in this lab doesn't change.** That's the migration story.
