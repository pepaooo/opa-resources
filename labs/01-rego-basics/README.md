# Lab 01: Rego basics

**Goal:** read and write simple Rego. Every later lab uses only these ideas.

The data is the fictional org in [`labs/lib/org.rego`](../lib/org.rego): six
users with departments, roles and clearances. Read it first, because it's short.

## The six ideas (all in `policy.rego`)

| # | Idea | Example | Read it as |
|---|---|---|---|
| 1 | Set rule | `engineers contains u if {...}` | "the set of every `u` for which the body is true" |
| 2 | Object rule | `role_count[u] := count(...)` | "a map from `u` to a value" |
| 3 | Function | `is_finance(u) if ...` | called like `is_finance("carol")` |
| 4 | `default` | `default anyone_restricted := false` | without it, "no match" is **undefined**, not `false` |
| 5 | Comprehension | `[u \| some u, user in org.users; ...]` | build a value inline |
| 6 | `input` | `input.user` | the request someone sent to OPA |

Three things that surprise newcomers:

- **The body is an AND.** Every line in `{ ... }` must be true.
- **Several rules with the same name are an OR.** See `within_working_hours` in lab 03.
- **Undefined ≠ false.** A rule whose body fails produces *nothing*. That's why
  allow-rules always start with `default allow := false`, which is how fail closed is done in Rego.

## Run it

```bash
opa test -v labs/lib labs/01-rego-basics/policy.rego labs/01-rego-basics/policy_test.rego

# everything the package computes
opa eval -f pretty -d labs/lib -d labs/01-rego-basics/policy.rego 'data.lab01.basics'

# with an input file
opa eval -f raw -d labs/lib -d labs/01-rego-basics/policy.rego -i labs/01-rego-basics/input.json 'data.lab01.basics.greeting'
```

> Pass the `.rego` **files**, not the lab folder, to `-d`. A folder would also load
> `input.json` as *data*. (`scripts/test.sh` does this for you.)

## Try changing it

1. Add a rule `contractors contains u if {...}` and query it.
2. Change `input.json` to `{"user": "nobody"}`. `greeting` becomes *undefined*
   (the output is empty), not an error. Why? `org.users["nobody"]` doesn't exist,
   so the body fails.
3. Paste `policy.rego` and `labs/lib/org.rego` into https://play.openpolicyagent.org and experiment there.
