# Presenter guide: Open Policy Agent, authorization as code

Read this top to bottom while you present. It follows the deck
(`talk/slides/out/opa-talk-60.pptx`) slide by slide. The Spanish deck
(`opa-talk-60-es.pptx`) has the same slides in the same order, so the numbers
work for both.

Each slide has:

- **Show:** what is on screen, so you know where you are.
- **Say:** what to say, written as spoken text. Don't read it word for word; it's
  there so you never get stuck.
- **Do:** only on demo slides. Exact commands, what you should see, and what to
  open if it fails.
- **Next:** the bridge to the next slide.

Total: 60 minutes, including about 4 minutes of Q&A. The slide speaker notes
hold the same content in short form.

---

## The day before

Run everything from the **repo root**.

```bash
brew install opa                                  # or see labs/00-setup
docker pull openpolicyagent/opa:1.23.0 python:3.12-slim
(cd demo && docker compose up -d --build && ./smoke.sh)
talk/record-fallback.sh                           # refresh the recordings in talk/recorded/
scripts/test.sh                                   # every policy test must PASS
talk/slides/make.sh                               # rebuild the decks
```

- [ ] `smoke.sh` ends with `all checks passed`.
- [ ] `scripts/test.sh` ends with `PASS` and `OK`.
- [ ] `talk/recorded/` has fresh files, including the `09-compose-*` ones.
- [ ] Open the deck in PowerPoint or Keynote and click through every slide once.
- [ ] Rehearse demos 2, 3, 5, 7 and 8 once from this guide.

## 15 minutes before

- [ ] Docker Desktop is running. Start the stack: `cd demo && docker compose up -d && ./smoke.sh && cd ..`
- [ ] Terminal open **at the repo root**. Font size large (at least 20pt), dark-on-light or high contrast.
- [ ] A second terminal tab, also at the repo root, for the live edit in demo 7.
- [ ] An editor open on `labs/07-ai-agent-tools/policy.rego`, line 23.
- [ ] `talk/demo-script.md` open somewhere you can copy from.
- [ ] `talk/recorded/` open in Finder, in case a demo fails.
- [ ] Notifications off. Wi-Fi isn't needed once the images are pulled.
- [ ] `git status` is clean in `labs/`. Demo 7 edits a file and you revert it.

## Timing at a glance

| Clock | Slides | Section |
|---|---|---|
| 0:00 | 1–2 | Opening |
| 0:02 | 3–9 | The problem |
| 0:08 | 10–17 | What OPA is |
| 0:17 | 18–31 | Reading Rego |
| 0:35 | 32–35 | IAM demos (demos 2, 3) |
| 0:43 | 36–40 | AI authorization (demos 5, 7) |
| 0:52 | 41–46 | Policy as code and audit (demo 8) |
| 0:56 | 47–48 | Q&A |

**Running late?** Skip slides 45 and 46. Then cut demo 3 to its second command
only. Never cut the quizzes: they are where people learn to read Rego.

**Running early?** Run demo 4 (separation of duties) after slide 35, or demo 6
(RAG) on slide 39. Both are in the Labs section at the end.

---

## Opening (0:00)

### 1 · Open Policy Agent: authorization as code

**Show:** title slide.

**Say:** "Today is about the half of IAM we don't usually see: authorization,
what someone is allowed to do once they're logged in. I'll show where Open
Policy Agent fits next to Okta and OpenText, and by the end you'll be able to read
a basic OPA policy and predict its answer."

### 2 · Agenda

**Show:** the seven parts of the talk.

**Say:** "We start with the problem, then what OPA is, then fifteen minutes of
reading its language, Rego, with a couple of quizzes. After that, live demos with
tokens, two identity providers and AI agents, and we finish with testing and
audit. The demos are live; if one fails I have recordings, so no stress."

**Next:** "So, what's the problem?"

## The problem (0:02)

### 3 · The problem: authorization is scattered

**Show:** three icons: copied in every app, nobody can audit it, change needs a release.

**Say:** "We centralized identity a long time ago. Okta and OpenText know who
everyone is. But the access rules, who can approve a payment, who can see a
salary, live inside each application. That gives us three pains. Each app reads
groups its own way. Nobody can answer 'who can approve payments?' without reading
code. And changing a rule means a release of every app that has a copy of it."

**Next:** "Let's separate the two words we use for all of this."

### 4 · Authentication vs authorization

**Show:** AuthN = who are you; AuthZ = what may you do, here and now.

**Say:** "Authentication is who you are: SSO, MFA, identities, groups, tokens.
That's our world. Authorization is what you may do, here and now, and today it's
usually decided inside each application, in custom code. Our tools feed
authorization, but the final decision is mostly out of our sight."

### 5 · The authorization landscape

**Show:** standards timeline (XACML, ALFA, AuthZEN) and two families of engines.

**Say:** "Several engines do this job. They differ in how you write rules. On the
left, policy as code: you write rules in a language, and they decide from
attributes. OPA is today's topic; Cerbos is the same family. On the right, policy
as data: access is stored as relationships, like 'alice is an editor of document
1', the model from Google's Zanzibar paper. OpenFGA is the engine behind Okta
Fine Grained Authorization. On top, the standards: XACML gave us the vocabulary,
and AuthZEN standardizes the question an app asks, so engines become swappable."

**Tip:** if someone asks "OPA or OpenFGA?": "Different families. OPA when the
rule is a condition on attributes; OpenFGA when the rule is a relationship graph.
Many companies use both. We'll cover them in later sessions."

### 6 · We already decoupled authentication

**Show:** before SSO, today with Okta, then with OPA.

**Say:** "Twenty-five years ago every app had its own login. We pulled it out
into an identity provider, and that's why Okta exists. OAuth gives a token, OIDC
says who you are, and a JWT means no extra lookups. But none of them says what
you can do in this app. OPA makes the same move for authorization that the IdP
made for login."

### 7 · Authorization today: hidden in every app

**Show:** a Python function with hard-coded group names and a magic number.

**Say:** "This is what authorization usually looks like. A hard-coded group name,
an `is_admin` flag, a limit of ten thousand. Now multiply it by every app, every
language, every team. Question for you: who can approve payments here, and where
is that decided? The honest answer is: in many places, in code we never review."

### 8 · Where our tools sit

**Show:** User → Okta / NetIQ → App → OPA.

**Say:** "Here's the split. The identity provider proves who you are and hands the
app a token. The app then asks OPA: is this allowed? The app enforces, OPA
decides."

### 9 · Enforce here, decide there

**Show:** table of PEP, PDP, PAP, PIP and what plays each role.

**Say:** "Four names you'll see in every diagram from now on. They come from
XACML, the older XML standard; OPA fills the same roles. The enforcement point is
the app or gateway: it asks and obeys. The decision point is OPA. The
administration point is Git: policies change through pull requests. The
information point is the JWT claims plus data bundles. The message for us: this
logic is an IAM topic too."

**Tip:** if asked "why not just check in the API gateway?": "It's fast, but
everything behind the gateway goes unchecked. Zero trust means every service
asks, and OPA keeps one set of rules instead of a copy per service."

**Next:** "So let's see what OPA actually is."

## What OPA is (0:08)

### 10 · What OPA is

**Show:** section slide: a general-purpose policy engine.

**Say:** "OPA, Open Policy Agent. A general-purpose policy engine."

### 11 · OPA: JSON in, decision out

**Show:** Request → Service (PEP) → OPA (PDP), with policy and data feeding OPA.

**Say:** "The model is simple. A request reaches your service. The service sends
OPA a question as JSON. OPA evaluates it against the policy, written in Rego, and
the data it already has, and sends back a decision, also JSON. The service
enforces it."

### 12 · Any JSON in, any JSON out

**Show:** example inputs, outputs and questions.

**Say:** "The input can be anything: a user name, a URL path, a Kubernetes object.
The output too: a boolean, a message, an object with reasons. That's why the same
engine can answer 'may user X do Y on Z?', 'which records can bob see?' and
'which rules does this deployment break?'"

### 13 · A decision is one HTTP call

**Show:** `POST /v1/data/slides/salary/allow` with an input, and `{"result": true}`.

**Say:** "This is the whole integration. The package name plus the rule name is
the URL. The question goes in `input`, the answer comes back in `result`. This
exact request is tested in our build, so it's real."

**Tip:** if someone asks about AuthZEN: "The OpenID AuthZEN Authorization API,
final in January 2026, standardizes this call as `POST /access/v1/evaluation`
with subject, action and resource, answering `{"decision": true}`. Core OPA
keeps its own API; OPA-based engines pass AuthZEN interop with a thin adapter,
and so do Cerbos, OpenFGA and Okta."

### 14 · Anything but true is a deny

**Show:** true → 200, false → 403, `{}` → 503, OPA down → 503.

**Say:** "Important for anyone integrating: an HTTP 200 from OPA is not an allow.
You have to read `result`. True means go ahead. False means OPA said no: 403.
An empty object means no rule matched and nobody decided, and OPA down means
the same: 503. In every case except true, the data is not served. Our demo app
does exactly this, and in demo 7 we'll stop OPA to see it."

### 15 · Where it runs

**Show:** sidecar, central service, Go library.

**Say:** "Three ways to run it. A sidecar next to each app, local HTTP, the usual
choice. A central service shared by several apps, over the network. Or embedded
as a Go library, in process. Policy and data live in memory, so decisions
usually take well under a millisecond, and OPA makes no external calls while
evaluating, unless a policy explicitly uses `http.send`."

### 16 · Distribute policy and observe its use

**Show:** bundle service → OPA → app, plus decision logs.

**Say:** "How do policies get to OPA? OPA pulls bundles, policy plus data, from a
bundle server: Git, CI, S3. It keeps deciding with the last good bundle, so a
slow server never blocks a decision. In the other direction, OPA reports status
and decision logs, which can go to the SIEM."

### 17 · OPA today

**Show:** Apache 2.0, CNCF graduated 2021, OPA 1.0 in December 2024, maintainers to Apple in August 2025.

**Say:** "Open source, Apache 2.0, a graduated CNCF project since 2021. OPA 1.0
came out in December 2024 with the modern Rego syntax you'll see today. In August
2025 OPA's creators and many maintainers joined Apple; the project stays at the
CNCF with open governance. It's used for APIs, Kubernetes, CI/CD, Terraform and
data filtering. One warning: most blog posts online are from 2018, with the old
syntax. I'll show you the difference."

**Next:** "Now the main part: reading Rego."

## Reading Rego (0:17)

Slow down here. This section is why people came. Read the code out loud.

### 18 · Reading Rego

**Show:** section slide: read a policy and predict its answer.

**Say:** "The goal for the next fifteen minutes: look at a policy and predict what
it answers. You don't need to write Rego, just read it."

### 19 · Anatomy of a policy

**Show:** `package`, `default allow := false`, `allow if { ... }`.

**Say:** "Three parts. `package` is the policy's name, and its path in the URL.
`default allow := false` is the answer when no rule applies. And `allow if`,
with a block in braces, is a rule. Read it out loud with me: allow is false,
unless every line inside the braces is true. Here: the method is GET, and the
path is salary followed by your own user name."

### 20 · Undefined is not false

**Show:** three bullets on undefined.

**Say:** "This one surprises everyone. If no rule matches and there is no
default, the result is not false. It's undefined: OPA has no answer. That's why
we write `default allow := false`, which turns 'nothing matched' into an explicit
no. And the app must treat anything that isn't true as a deny. Fail closed."

### 21 · Inside a rule, lines are AND

**Show:** the "read your own salary" rule.

**Say:** "Inside a rule, every line must be true for the rule to apply. Line one
AND line two. If any line is false, the rule doesn't apply."

### 22 · Rules with the same name are OR

**Show:** two `allow` rules: admin with MFA, or auditor.

**Say:** "Several rules with the same name are OR: any one is enough. Here an
admin needs MFA; an auditor doesn't. Quick question: an admin without MFA?"

Wait for an answer. **Answer:** false. The first rule fails on MFA, the second
rule needs the auditor role, and the default is false.

### 23 · input vs data

**Show:** input = the request; data = what OPA already knows.

**Say:** "Two sources of facts. `input` is the request, sent with every question:
who, what action, which resource, context like time or device. `data` is what OPA
already knows: roles, org chart, resource owners, often exported from the IGA,
loaded through bundles and refreshed in the background."

### 24 · some … in: search a collection

**Show:** `is_manager`, which walks `data.managers` with `some employee, managers in`.

**Say:** "`some ... in` walks a collection. Here it goes through the managers
map, giving us each employee and their manager list in turn. Read it as: is
there some employee whose manager list contains the person asking? If there is,
`is_manager` is true."

**Tip:** with one variable, `some x in data.managers` gives the values (the
manager lists), not the names. To get the names, ask for both: `some employee,
managers in`.

### 25 · Worked example: read your own salary

**Show:** rule 1, employees read their own salary.

**Say:** "This is the classic example from the original OPA deck, rewritten in
the current syntax. Rule one: employees can read their own salary."

### 26 · Worked example: …and their reports

**Show:** rule 2, managers read their reports' salaries; the `data.managers` map.

**Say:** "Rule two: and the salary of anyone they manage. Read it top to bottom:
the path starts with salary, `:=` takes the employee's name from the path, and
the caller must be in that employee's manager list. The data says bob's
managers are alice and fred, and alice's manager is fred."

### 27 · Worked example: your turn

**Show:** "Can alice read bob's salary?" with the rule and the input.

**Say:** "Your turn. alice asks for bob's salary. Allowed or not?"

Wait for answers. **Answer:** true. alice is in bob's manager list, so rule 2
applies. Follow-ups if there's time: bob reading his own is true (rule 1); dave
reading bob's is false, he's neither bob nor one of his managers.

### 28 · Old syntax you'll still see online

**Show:** the same rule before OPA 1.0 and in OPA 1.x.

**Say:** "If you search online you'll find the left version. What changed in OPA
1.0: rules need `if`, and sets use `contains`. Keywords like `in` and `every`
don't need an import anymore. Modern style also uses `:=` and `==` instead of
`=`, and `x in list` instead of `list[_]`, but the old forms still work. If you
see `allow = true {` without `if`, you're reading a 2018 blog."

### 29 · Quiz 1: RBAC

**Show:** "dave is an engineer: he can work on repos and tickets. He asks to
approve a payment. What does OPA say?" (lab 02).

**Say:** "Quiz one. Role-based access. dave is an engineer, so he can work on
repos and tickets. He asks to approve a payment. What does OPA say?"

Wait. **Answer:** false. dave is an engineer; `payments:approve` belongs to the
`payments-approver` role, which he doesn't have.

### 30 · Quiz 2: ABAC

**Show:** "dave is a contractor. It's 19:00. Is he within working hours?" (lab 03).

**Say:** "Quiz two. Attribute-based. dave is a contractor, it's seven in the
evening. Is he within working hours?"

Wait. Most people say false. **Answer:** undefined. The employee rule doesn't
apply, the contractor rule fails on the hour, and `within_working_hours` has no
default. Remind them of slide 20: undefined is not false. The final `allow` is
still false, because `allow` does have a default.

### 31 · Cheat sheet

**Show:** table of what you see and what it means.

**Say:** "Here's everything on one slide: package, default, AND inside a rule, OR
across rules, input, data, some-in, and undefined. Take a photo if you like; I'll
leave it up for a moment."

**Next:** "Now let's see this with real tokens."

## IAM demos (0:35)

### 32 · IAM demos

**Show:** section slide: from token to decision.

**Say:** "Now the part that's closest to our daily work: tokens from an identity
provider."

### 33 · Trust begins before the OPA call

**Show:** IdP → signed token → App (PEP) → token + action → OPA, with `data.org`.

**Say:** "Before OPA decides anything, someone has to verify the token. In lab 4,
the app passes the raw token and the action, and the policy itself checks the
signature, expiry, issuer and audience, then turns the token's groups into
permissions using the org data. OPA doesn't have to believe anyone: it checks
the proof itself.

Many teams do it differently: the gateway checks the token, then passes OPA only
the claims as plain JSON, like user carol, groups finance-analyst. That's
simpler, but plain JSON has no signature, so OPA can't spot fake claims. It
relies on the gateway really doing the check, and on nothing getting around the
gateway. Think of a bouncer who checks your ID and gives you a wristband: the
bar inside only looks at wristbands.

Either way, input is a claim, not a fact. Never take the user from a header or
the request body."

**Tip:** if someone asks which is better: checking in the gateway is common and
fine, because the token is checked once at the edge, as long as nothing can
reach the app or OPA without going through the gateway, for example with mTLS.
Checking in OPA as well is defense in depth: forward the original token, and
forged claims are still refused if something gets past the gateway.

**Tip:** a good question to ask the room: "How fast do leavers and group changes
reach the token, and the data OPA holds?"

If it comes back to you, the answer has two halves:

- **The token changes only as fast as it expires.** Its claims are frozen when
  it's issued, so a leaver's token keeps the old groups until it expires: often
  an hour by default, configurable in Okta and NetIQ. Best practice: short-lived
  access tokens (about 5–15 minutes), revoke the refresh token and session on
  deprovisioning, and for the most sensitive apps push revocation right away with
  OpenID Shared Signals / CAEP or Okta Universal Logout.
- **OPA's data changes only as fast as the pipeline.** IGA/IdP export → bundle
  server → OPA's poll (for example every 30–120 seconds). Best practice: export
  on change events, not overnight; keep the poll short or push updates (OPA's
  data API, OPAL); and alert when the bundle is stale (OPA's status API shows the
  last activation).
- **The design rule:** facts that must take effect fast go in `data`, checked on
  every request, so they override a still-valid token. For example
  `deny if input.user in data.org.disabled_users` blocks a leaver within a minute
  or two, even if their token is valid for another 40.

One-liner: "The token is a snapshot. Keep it short, put what must change fast in
OPA's data, and update that data on events, not overnight."

### 34 · Decide from a signed token

**Show:** the lab 04 rule: `tokens.verify`, then the groups check.

**Do: Demo 2 (lab 04).** Terminal at the repo root.

1. Show what the identity provider hands the app:

   ```bash
   opa eval -f pretty -d labs/lib 'io.jwt.decode(data.tokens.mint(data.fixtures.okta_claims("carol")))[1]'
   ```

   **Expect:** carol's claims: `iss` is the Okta issuer, `groups` are
   `finance-analyst` and `payments-creator`.

2. Ask for a decision:

   ```bash
   opa eval -f raw -d labs/lib -d labs/04-jwt-claims/policy.rego \
     'data.lab04.jwt.allow with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "action": "invoices:read"}'
   ```

   **Expect:** `true`.

3. Optional: press the up arrow, change `invoices:read` to `payments:approve`, run
   it again. **Expect:** `false`.

**Say:** "This is what the IdP hands us. OPA verifies it, then decides. Change
the action to `payments:approve` and it's false: carol creates payments, she
doesn't approve them."

**If it fails:** open `talk/recorded/04-jwt-decode.txt` and `04-jwt-allow.txt`.

### 35 · Same policy, two identity providers

**Show:** Okta-style and NetIQ-style tokens normalized by one file.

**Do: Demo 3 (lab 05).**

1. Show how differently the two providers describe the same person:

   ```bash
   opa eval -f pretty -d labs/lib '[data.fixtures.okta_claims("bob"), data.fixtures.netiq_claims("bob")]'
   ```

   **Expect:** two objects. Okta has `groups` and `dept`; NetIQ has LDAP-style
   `roles` like `cn=payments-approver,ou=roles,o=ardent`, plus `mail` and `department`.

2. Ask the same question with both tokens:

   ```bash
   for p in okta netiq; do
     opa eval -f raw -d labs/lib -d labs/05-vendor-neutral/policy.rego \
       "data.lab05.neutral.allow with input as {\"token\": data.tokens.mint(data.fixtures.${p}_claims(\"bob\")), \"action\": \"payments:approve\"}"
   done
   ```

   **Expect:** `true` and `true`.

**Say:** "Same person, two very different tokens, the same answer. Only
`labs/lib/identity.rego` knows the difference. Swapping identity providers
touches one file, not every rule. For a team that runs both Okta and OpenText,
that's the point."

**If it fails:** `talk/recorded/05-two-tokens.txt` and `05-same-decision.txt`.

**Next:** "Now a new kind of identity: AI agents."

## AI authorization (0:43)

### 36 · AI authorization

**Show:** section slide: agents are a new kind of identity.

**Say:** "Agents are a new kind of identity, and they act on behalf of people."

### 37 · AI agents act on behalf of people

**Show:** Dave → AI agent → Gateway (PEP) → Tool, with the gateway asking OPA.

**Say:** "The risk has a name: the confused deputy. An agent that does for you
what you couldn't do yourself. The usual pattern today: the agent never calls the
tool directly. Its call goes through a gateway, often an MCP server or an API
gateway, carrying the user's token and the agent's identity. The gateway asks
OPA, and OPA allows only what both the agent and the user may do. High-risk
tools, like creating a payment transfer, also need approval from a different
person."

### 38 · Effective rights = agent ∩ user

**Show:** `effective := agents[input.agent] & users[input.user]`.

**Say:** "Here's that rule. Effective permissions are the intersection: what the
agent may do, and what the user may do. The agent never adds rights."

**Do: Demo 5 (lab 07).**

1. The confused deputy, blocked:

   ```bash
   opa eval -f pretty -d labs/lib -d labs/07-ai-agent-tools/policy.rego \
     'data.lab07.agents.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("dave")), "agent_id": "support-copilot", "tool": "crm.get_customer"}'
   ```

   **Expect:** `"allow": false`, `effective_permissions: ["tickets:read"]`,
   reason `user dave is not allowed customers:read`.

2. A high-risk tool with a second person's approval:

   ```bash
   opa eval -f pretty -d labs/lib -d labs/07-ai-agent-tools/policy.rego \
     'data.lab07.agents.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "agent_id": "finance-agent", "tool": "payments.create_transfer", "approval": {"approved_by": "bob"}}'
   ```

   **Expect:** `"allow": true`, no reasons.

**Say:** "The agent could read customers, but dave can't, so through the agent he
still can't. For high-risk tools a different human must approve. In this lab the
approval is just a name; in production it would be a signed approval token or a
lookup in the workflow system."

**If it fails:** `talk/recorded/07-confused-deputy.txt` and `07-approved-transfer.txt`.

### 39 · RAG: filter what the AI can retrieve

**Show:** three bullets on filtering documents for an assistant.

**Say:** "The other AI case: retrieval. An assistant should only use documents the
user is allowed to see, otherwise the AI becomes a way around the source
permissions. OPA can check each retrieved document against the user, that's lab
8, and with partial evaluation it can turn the policy into a search filter you
push into the vector database."

**If someone asks what RAG is:** retrieval-augmented generation, the way most
company assistants answer questions about internal documents. The question is
used to search a document store (usually a vector database), the best-matching
chunks go into the prompt, and the model answers from them. The model knows
nothing about the company except what retrieval hands it.

**Why it's an authorization problem:** the search finds the most relevant
documents, not the ones the user may read. If carol in finance asks something and
the best match is a restricted security document, the model summarizes it for
her, and nobody ever sees "access denied".

**Where OPA fits (lab 08, `labs/08-rag-filtering/policy.rego`):** between the
search and the prompt.

```
question → vector search → candidate docs → OPA: which may carol see? → only those go into the prompt
```

The app sends carol's token and the candidate documents with their labels
(department, classification, allowed groups). A document is allowed when her
clearance covers its classification (public 0, internal 1, confidential 2,
restricted 3) and it is public, from her department, or shared with one of her
roles. With the lab's example, carol (finance, clearance 2) gets `["d1", "d3"]`:
d1 is public, d3 is finance-confidential, and d4 (restricted, security) is
dropped, so it never reaches the model.

**Partial evaluation (the third bullet):** filtering after the search has a gap:
if the top 10 results are all forbidden, carol gets no answer even though allowed
documents exist further down. The better version filters inside the search: ask
OPA "what would make a document allowed for carol?" with the document unknown,
and it returns conditions like `classification = "public"`, or
`classification = "confidential"` and `department = "finance"`. The app turns
those into the vector database's metadata filter. The rules still live in one
place, the policy, but the search engine enforces them. Full output in
`labs/08-rag-filtering/partial-expected.txt`.

One-liner: "The model can only leak what retrieval gives it. Put OPA between the
search and the prompt, or better, turn the policy into the search filter."

**Running early?** Run demo 6 here (see the Labs section, lab 08).

### 40 · Live: the app has no authorization code

**Show:** three bullets: edit policy, stop OPA, one engine for people, services and agents.

**Do: Demo 7 (the live stack).** The stack must be running (`docker compose ps`
shows `app` and `opa`).

1. Smoke test and one real request through the app:

   ```bash
   cd demo && ./smoke.sh
   curl -s -X POST -H "Authorization: Bearer $(cat tokens/okta-bob.jwt)" -H "X-Agent-Id: support-copilot" \
     localhost:8080/agent/tools/crm.get_customer
   ```

   **Expect:** eight `PASS` lines and `all checks passed`; then the curl returns
   customer data (HTTP 200). bob may read customers, and so may the agent.

2. **Live edit.** In the editor, open `labs/07-ai-agent-tools/policy.rego`.
   On line 23, delete `"customers:read", ` from the `support-copilot` entry and
   save. Rerun the curl (up arrow). **Expect:** `forbidden`, HTTP 403. No
   restart, no redeploy. Then revert, from the second terminal tab at the repo
   root:

   ```bash
   git checkout labs/07-ai-agent-tools/policy.rego
   ```

3. **Decision log.** Still in `demo/`:

   ```bash
   docker compose logs --no-log-prefix opa | grep decision_id | tail -1
   ```

   **Expect:** one JSON line with `decision_id`, the `input` (including the full
   token), the `result`, and the OPA version.

4. **Fail closed.**

   ```bash
   docker compose stop opa
   ```

   Rerun the curl. **Expect:** HTTP 503, no data. Then bring it back:
   `docker compose start opa`.

**Say:** "The app has no idea what an agent or a role is. Policy changed, behavior
changed, nothing redeployed. Every decision is logged. If OPA is down, nobody
gets in. One engine for people, services and AI agents."

**If it fails:** don't debug on stage. Open `talk/recorded/09-compose-smoke.txt`,
`09-compose-deputy.txt` and `09-decision-log.txt`. If the live edit doesn't take
effect, `docker compose restart opa`. More fixes in `talk/fallback.md`.

**Before moving on:** make sure you ran `docker compose start opa` and the
`git checkout`. Stay in `demo/`: demo 8 starts with `cd ..`.

**Next:** "Last part: treating access rules like code."

## Policy as code and audit (0:52)

### 41 · Policy as code and audit

**Show:** section slide: reviewable, tested, auditable.

**Say:** "Reviewable, tested, auditable."

### 42 · Access rules, tested like code

**Show:** tests, including attacks; CI runs them on every change.

**Do: Demo 8.**

```bash
cd .. && scripts/test.sh
```

**Expect:** the formatting and strict checks, then `PASS: 96/96` for the policy
tests and `OK` for the app tests.

**Say:** "Every rule you saw has tests, including the attacks: expired tokens,
tampered tokens, untrusted issuers. GitHub runs them on every change, so access
rules get code review like any other code."

**If it fails:** `talk/recorded/10-tests.txt`.

### 43 · Every decision is logged

**Show:** decision logs to the SIEM; mask secrets.

**Say:** "Every decision is logged with its input, result, policy version and a
decision ID. Send them to the SIEM and you can answer who was allowed what, and
why. One warning from the demo: that log contained the full token. In
production, mask tokens and secrets with `system.log.mask` before logging. The
message for IAM: access rules become auditable artifacts."

### 44 · Who owns each piece?

**Show:** policy owner, app / gateway team, data owners, operations.

**Say:** "OPA doesn't replace the IdP or the IGA; it consumes what they produce.
So who owns each piece? Let's do it with a real case. Pick an access decision
from our environment: an app behind Okta, a role managed in OpenText."

Let the room choose. Write down: who owns the policy, where it is enforced,
which source of data is trusted, and what happens if OPA is down. Spend two
minutes, not more.

### 45 · Same engine, other places

**Skippable.** **Show:** Gatekeeper, Envoy, Conftest.

**Say:** "The same engine works elsewhere. Gatekeeper checks Kubernetes resources
before the cluster admits them. Envoy asks OPA on every request in a service
mesh. Conftest tests Terraform plans and config files in CI. Same Rego, same
engine; only the input changes."

### 46 · Tools for writing and distributing policy

**Skippable.** **Show:** Playground, Regal, Conftest, OPA Control Plane.

**Say:** "If you want to try it: the Rego Playground runs policies in the browser.
Regal is the linter, and it catches mistakes in your editor. Conftest we just
saw. OPA Control Plane builds and publishes policy bundles; it's young, still at
0.x."

**Next:** "That's it. Questions?"

## Q&A (0:56)

### 47 · Q&A

**Show:** "Questions?"

Seed questions if the room is quiet:

- **Does OPA replace Okta or OpenText?** No. They authenticate and manage
  identities; OPA decides. OPA consumes their tokens and data.
- **Where does the data come from?** Token claims, plus data pushed or pulled
  into OPA through bundles, for example org data exported from the IGA.
- **Performance?** Decisions are in memory, usually under a millisecond, next to
  the app.
- **Who writes the policies?** Security and IAM define the rules, app teams
  integrate, and everything is reviewed in pull requests.
- **AI agents with real LLMs?** The same policy. The LLM only chooses which tool
  to ask for; the gateway and OPA decide whether it may.
- **OPA, Cerbos or OpenFGA?** Same problem, different models. Cerbos is policy as
  code like OPA, focused on applications. OpenFGA stores relationships, Zanzibar
  style. Later sessions will cover both.

### 48 · Resources

**Show:** docs, Playground, Regal, this repo.

**Say:** "Everything is in the repo: the labs, the demos, this deck and its
script. Start with `STUDY-PLAN.md`. Thank you."

---

## Labs: details for following along

The deck uses labs 02, 03, 04, 05 and 07 directly. This section gives every lab,
so you can rehearse, answer questions, or run an extra demo. Each lab folder has
its own README with more detail. Run everything from the repo root.

The shared files in `labs/lib` are used by every lab:

- `org.rego`: the fictional company (`ardent`): users alice, bob, carol, dave,
  erin, frank; their roles; and which permissions each role grants.
- `tokens.rego`: mints and verifies JWTs with a public, test-only key.
- `fixtures.rego`: simulated Okta-style and NetIQ-style claims per user.
- `identity.rego`: turns either token shape into one normalized identity.

Who's who, so you can answer "why?" on the spot:

| User | Department | Roles | Notes |
|---|---|---|---|
| alice | engineering | engineer | Manages bob in the salary example |
| bob | finance | finance-analyst, payments-approver | Can approve payments |
| carol | finance | finance-analyst, payments-creator | Creates payments, can't approve |
| dave | engineering | engineer | Contractor, clearance 1 |
| erin | security | iam-admin | |
| frank | finance | payments-creator, payments-approver | A toxic pair: can create and approve |

### Lab 00: setup and your first policy

**Teaches:** install OPA, evaluate a policy, run a test.

```bash
echo '{"name": "you"}' | opa eval -d labs/00-setup/hello.rego -I 'data.lab00.hello.greeting'
opa test -v labs/00-setup
```

**Try it:** change the greeting to `sprintf("welcome, %s", ...)` and rerun the test.

### Lab 01: Rego basics (demo 1, optional)

**Teaches:** rules, sets, functions, defaults and input. Everything later uses
only these ideas.

```bash
opa eval -f pretty -d labs/lib -d labs/01-rego-basics/policy.rego 'data.lab01.basics'
opa eval -f raw -d labs/lib -d labs/01-rego-basics/policy.rego -i labs/01-rego-basics/input.json 'data.lab01.basics.greeting'
```

**Expect:** every rule value the package computes (`engineers`, `role_count`, ...).
**Say:** "Rules are just named values computed from data."
**Try it:** set `input.json` to `{"user": "nobody"}`: `greeting` becomes undefined.

### Lab 02: RBAC (quiz 1)

**Teaches:** user → roles → permissions; allow when the action is one of the
user's permissions.

```bash
opa eval -f raw -d labs/lib -d labs/02-rbac/policy.rego -i labs/02-rbac/input.json 'data.lab02.rbac.allow'
opa eval -f pretty -d labs/lib '{u: data.org.user_permissions(u) | some u, _ in data.org.users}'
```

**Expect:** `true`, then each user's permission set.
**Point to make:** RBAC has no context. frank has `payments-approver`, so RBAC
would let him approve his own payment. Lab 06 fixes that.

### Lab 03: ABAC (quiz 2)

**Teaches:** decide from attributes of the subject, the resource and the context
(time, device).

```bash
opa eval -f raw -d labs/lib -d labs/03-abac/policy.rego -i labs/03-abac/input.json 'data.lab03.abac.allow'
opa eval --explain=full -f pretty -d labs/lib -d labs/03-abac/policy.rego \
  -i labs/03-abac/input.json 'data.lab03.abac.allow' | grep Fail
```

**Expect:** `false` (dave is a contractor, and the input says hour 20); then the
failing lines, which answers "why was it denied?".
**Try it:** set `"hour": 10` in `input.json`: now it's allowed.

### Lab 04: decisions from JWT claims (demo 2)

**Teaches:** verify a token (signature, expiry, audience, issuer), then decide
from its groups.

```bash
opa test -v labs/lib labs/04-jwt-claims
```

**Expect:** every test passes, including the attacks: expired, tampered, wrong
issuer, garbage token. The demo commands are on slide 34.

### Lab 05: one policy, any identity provider (demo 3)

**Teaches:** a thin normalization layer between the token and the rules.

```bash
opa eval -f pretty -d labs/lib '[data.identity.normalize(data.fixtures.okta_claims("bob")), data.identity.normalize(data.fixtures.netiq_claims("bob"))]'
opa test -v labs/lib labs/05-vendor-neutral
```

**Expect:** the same `username`, `department` and `roles` from both tokens;
only `source` differs (`okta` or `netiq`). The tests prove every user gets the
same decision from both token shapes. The demo commands are on slide 35.

### Lab 06: separation of duties (demo 4, optional)

**Teaches:** runtime SoD (no self-approval) and an access-review report of toxic
role pairs from the same rules. Good extra demo after slide 35.

```bash
opa eval -f pretty -d labs/lib -d labs/06-separation-of-duties/policy.rego \
  'data.lab06.sod.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("frank")), "request": {"id": "PAY-1001", "created_by": "frank", "amount": 5000}}'
opa eval -f pretty -d labs/lib -d labs/06-separation-of-duties/policy.rego 'data.lab06.sod.toxic_assignments'
```

**Expect:** `allow: false` with reason `cannot approve your own request`; then
frank listed as a toxic assignment.
**Say:** "frank has the approve role, so a pure role check would let him through.
Context stops him. And the same rule base produces the access-review report."

### Lab 07: AI agent tools (demo 5, and demo 7's live edit)

**Teaches:** effective rights = agent ∩ user; approval by a different person
for high-risk tools.

```bash
opa test -v labs/lib labs/07-ai-agent-tools
```

**Where things are:** agent permissions on lines 23–24 of `policy.rego`;
high-risk tools on line 36 (`payments.create_transfer`, `iam.reset_mfa`). The
demo commands are on slide 38.

### Lab 08: RAG filtering (demo 6, optional)

**Teaches:** filter retrieved documents per user, and turn the policy into a
search filter with partial evaluation. Good extra demo on slide 39.

```bash
opa eval -f pretty -d labs/lib -d labs/08-rag-filtering/policy.rego \
  'data.lab08.rag.allowed_ids with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "documents": [{"id": "d1", "department": "engineering", "classification": "public"}, {"id": "d3", "department": "finance", "classification": "confidential"}, {"id": "d4", "department": "security", "classification": "restricted", "acl_groups": ["iam-admin"]}]}'
opa eval --partial --unknowns input.document -d labs/lib -d labs/08-rag-filtering/policy.rego -f source \
  'data.lab08.rag.allowed(input.document, data.identity.normalize(data.fixtures.okta_claims("carol")))'
```

**Expect:** `["d1", "d3"]`; then a list of OR'ed conditions on `input.document.*`.
**Say:** "Search returned three documents; carol may see two. The second command
turns the policy into a filter, which is how you'd push it into the vector database."

### The demo stack (demo 7)

Two containers: the app (`demo/app/app.py`, port 8080) enforces, and OPA (port
8181) decides. OPA loads `labs/lib`, `demo/policies` and lab 07 with live reload.
Tokens are pre-minted in `demo/tokens/`.

```bash
cd demo
docker compose up -d --build     # start
./smoke.sh                       # 8 requests, each with its expected status
docker compose down              # stop, after the talk
```

Ask OPA directly, the same call the app makes:

```bash
curl -s localhost:8181/v1/data/demo/api/decision \
  -d "{\"input\": {\"method\": \"GET\", \"path\": \"/invoices/42\", \"token\": \"$(cat tokens/okta-alice.jwt)\"}}"
```

---

## If something breaks

Rule of thumb: **don't debug on stage.** Say "here's what it shows" and open the
recording in `talk/recorded/`.

| Symptom | Do this |
|---|---|
| `opa: command not found` | `docker run --rm -v "$PWD":/w -w /w openpolicyagent/opa:1.23.0 eval ...` with the same arguments. |
| Docker or Compose fails | Show `talk/recorded/09-compose-*.txt` and explain with slide 40. |
| Smoke test shows a FAIL | `cd demo && docker compose down && docker compose up -d --build`, rerun. Still failing: recordings. |
| Live edit has no effect | `docker compose restart opa`, then revert with `git checkout labs/07-ai-agent-tools/policy.rego`. |
| Quoting breaks in a command | Copy it from `talk/demo-script.md`. |
| Port 8080 or 8181 in use | Stop the other process, or change the left-hand port in `demo/docker-compose.yml`. |

More detail in `talk/fallback.md`.

## After the talk

```bash
git status                          # labs/ must be clean (demo 7 reverted)
(cd demo && docker compose down)
```

Share the repo link and point people to `STUDY-PLAN.md` and the labs.
