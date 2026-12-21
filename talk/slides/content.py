"""The talk's slides, in order. Data only: rendering lives in render.py.

Bullets: a leading two spaces makes a sub-bullet. Code refs: see snippets.load_code.
"""

from .model import Code, Quiz, Slide, quiz

SN = "talk/slides/snippets/"
SALARY_FILES = (SN + "salary.rego", SN + "salary_data.json")

S = Slide  # short alias for readability below

SLIDES: tuple[Slide, ...] = (
    S("title", "Open Policy Agent: authorization as code",
      bullets=("Where OPA fits next to Okta and OpenText, and how to read its policies",)),
    S("bullets", "Agenda", bullets=(
        "The problem: authorization is scattered",
        "What OPA is",
        "Reading Rego: enough to read a policy",
        "IAM demos: tokens, two identity providers",
        "AI authorization: agents and RAG",
        "Policy as code and audit",
        "Q&A",
    ), notes="60 minutes. Demos are live; recordings are in talk/recorded/ if anything fails."),

    # ---------------------------------------------------------------- 0:02
    S("diagram", "The problem: authorization is scattered", diagram="three_pains",
      bullets=("Identity is centralized in Okta and OpenText. Access rules are not.",),
      notes="Three pains your team already feels: every app interprets groups its own way, "
            "nobody can answer 'who can approve payments?' without reading code, "
            "and changing a rule means a release of every app. The next slides show where this comes from."),
    S("bullets", "Authentication vs authorization", bullets=(
        "Authentication: who are you?",
        "  Okta, OpenText / NetIQ: SSO, MFA, identities, groups, tokens",
        "Authorization: what may you do, here, now?",
        "  Usually decided inside each application, in custom code",
        "IAM tools feed authorization. The final decision is often out of our sight.",
    )),
    S("diagram", "The authorization landscape", diagram="authz_landscape",
      bullets=("Several engines do this job. They differ in how you write the rules.",),
      notes="Rebuilt from 'AuthZEN: the OpenID Connect of Authorization' (Gazitt, Brossard, Farahmand; "
            "Gartner IAM Summit London 2025).\n"
            "Policy as code (ABAC): rules are written in a language and decide from attributes. "
            "OPA is today's topic; Cerbos is the same family, with YAML policies built for app authorization.\n"
            "Policy as data (ReBAC): access is stored as relationships (alice is editor of doc 1), in the "
            "style of Google's Zanzibar paper (USENIX ATC 2019). OpenFGA is the open-source engine behind "
            "Okta Fine Grained Authorization.\n"
            "Standards: XACML (OASIS, 1.0 in 2003) gave us PEP/PDP; ALFA is a readable syntax for it; "
            "AuthZEN standardizes the question, not the policy language."),
    S("diagram", "We already decoupled authentication", diagram="idp_decoupled",
      bullets=("OAuth gets a token, OIDC says who you are, a JWT needs no lookup.",
               "None of them says what you may do in this app. OPA does that part."),
      notes="Story from Anders Eknert's talk 'Zero Trust API Authorization with OPA' (Nordic APIs, 2023): "
            "25 years ago we moved login out of every app into an identity provider. "
            "OPA does the same move for authorization. Okta is the first step of this story."),
    S("code", "Authorization today: hidden in every app",
      bullets=("Hard-coded group names, magic numbers, one copy per app",),
      code=(Code(SN + "scattered_authz.py.txt"),),
      notes="Ask: who can approve payments, and where is that decided? Usually: in many places, "
            "in code we never review. Inconsistent, hard to audit, slow and risky to change."),
    S("diagram", "Where our tools sit", diagram="idp_opa",
      bullets=("The identity provider proves who you are. OPA decides what you may do.",)),
    S("diagram", "Enforce here, decide there", diagram="xacml_roles",
      bullets=("These four role names come from XACML, the older XML standard for access policies. OPA fills the same roles.",),
      notes="These four words come back on every diagram from here on. IAM takeaway: authorization "
            "logic is IAM's business too.\n"
            "If someone asks 'why not just check at the API gateway?': a gateway check is fast, but "
            "service-to-service calls behind it go unchecked. Zero trust means every service asks, and "
            "OPA keeps that one set of rules instead of a copy in every service (Eknert talk, 2023)."),

    # ---------------------------------------------------------------- 0:08
    S("section", "What OPA is", bullets=("A general-purpose policy engine",)),
    S("diagram", "OPA: JSON in, decision out", diagram="pep_pdp",
      bullets=("The service sends a question as JSON. OPA answers with JSON.",)),
    S("bullets", "Any JSON in, any JSON out", bullets=(
        "Input examples",
        '  "alice"   ["v1", "users", "bob"]   {"kind": "Pod", ...}',
        "Output examples",
        '  true   "request rejected"   {"allow": false, "reasons": [...]}',
        "Questions it answers",
        "  Can user X do Y on resource Z?  Which records may bob see?",
        "  What rules does this deployment break?",
    ), notes="From the original OPA deck: the service can be a custom app, an API gateway, "
             "a message broker, the Kubernetes API server, a CI/CD pipeline."),
    S("code", "A decision is one HTTP call",
      bullets=("package slides.salary + rule allow = the URL. The answer is under result.",),
      code=(Code(SN + "decision_http.txt"),),
      notes="This is the salary policy we read later, asked over OPA's REST API. "
            "A test runs this exact input through OPA and checks the answer is true.\n"
            "If someone asks about AuthZEN: the OpenID AuthZEN Authorization API (Final Specification, "
            "January 2026) standardizes this question as POST /access/v1/evaluation with subject, action, "
            "resource and context, answered with {\"decision\": true}. Core OPA keeps its own /v1/data API; "
            "OPA-based engines pass the AuthZEN interop tests through a thin adapter, and so do Cerbos, "
            "OpenFGA and Okta. Like OIDC for login, it lets apps swap engines without code changes.\n"
            "Sources: https://openid.net/specs/authorization-api-1_0.html and "
            "https://openid.net/authorization-api-1-0-final-specification-approved/"),
    S("diagram", "Anything but true is a deny", diagram="fail_closed",
      bullets=("403: OPA said no. 503: nobody decided. Both withhold the data.",),
      notes="An HTTP 200 from OPA is not an allow: read result. Our demo app (demo/app/app.py) does "
            "exactly this, and demo 7 stops OPA to show the 503. Undefined comes back as {} with no result."),
    S("diagram", "Where it runs", diagram="deployments",
      bullets=("Policy and data are held in memory: decisions typically take well under a millisecond.",),
      notes="Pick by latency, availability and who operates it. Sidecar is the common default: "
            "no network hop, and it keeps working if a central service is down. "
            "No external calls during evaluation, unless a policy explicitly uses http.send."),
    S("diagram", "Distribute policy and observe its use", diagram="bundles_logs",
      bullets=("Management traffic and decision traffic are separate: a slow bundle server never blocks a decision.",),
      notes="Bundles: OPA polls a bundle server for policy and data, and keeps deciding with the last good "
            "bundle. Status and decision logs report back what was loaded and what was decided."),
    S("bullets", "OPA today", bullets=(
        "Open source (Apache 2.0); CNCF graduated project since February 2021",
        "OPA 1.0, December 2024: the modern Rego syntax you'll see today",
        "August 2025: OPA's creators and many maintainers joined Apple",
        "  OPA stays a CNCF project with open governance",
        "Used for APIs, Kubernetes, CI/CD, Terraform, data filtering",
    ), notes="Sources, in case someone asks:\n"
             "CNCF graduation, 4 Feb 2021: https://www.cncf.io/announcements/2021/02/04/"
             "cloud-native-computing-foundation-announces-open-policy-agent-graduation/\n"
             "OPA v1.0.0 released 20 Dec 2024: https://github.com/open-policy-agent/opa/releases/tag/v1.0.0\n"
             "Maintainers join Apple, 20 Aug 2025: https://openpolicyagent.org/blog/"
             "note-from-teemu-tim-and-torin-to-the-open-policy-agent-community-2dbbfe494371\n"
             "The reference deck we found online was from 2018: CNCF Sandbox, old syntax."),
    S("section", "Reading Rego", bullets=("Goal: read a policy and predict its answer",)),
    S("code", "Anatomy of a policy",
      bullets=("package: a name · default: the answer if no rule matches · allow if { }: a rule",),
      code=(Code(SN + "anatomy.rego#anatomy"),),
      notes="Read it aloud: allow is false, unless every line in the braces is true."),
    S("bullets", "Undefined is not false", bullets=(
        "If no rule matches and there is no default, the result is undefined",
        "default allow := false turns 'nothing matched' into an explicit no",
        "The app must treat anything but true as deny: fail closed",
    )),
    S("code", "Inside a rule, lines are AND",
      bullets=("Every line must be true for the rule to match",),
      code=(Code(SN + "salary.rego#salary-own"),)),
    S("code", "Rules with the same name are OR",
      bullets=("Any one matching rule is enough",),
      code=(Code(SN + "andor.rego"),),
      notes="Admin needs MFA; auditor does not. Ask: an admin without MFA? (false)"),
    S("bullets", "input vs data", bullets=(
        "input: the request, sent with each question",
        "  who is asking, what action, which resource, context (time, device)",
        "data: what OPA already knows",
        "  roles, org chart, resource owners, often exported from the IGA",
        "  loaded with bundles, refreshed in the background",
    )),
    S("code", "some … in: search a collection",
      bullets=("Is there an employee whose manager list contains the caller?",),
      code=(Code(SN + "salary.rego#salary-is-manager"),),
      notes="some employee, managers in data.managers walks the map: key and value on each step. "
            "With one variable, some x in obj gives the values (the manager lists), not the names."),
    S("code", "Worked example: read your own salary",
      bullets=("\"Employees can read their own salary…\"",),
      code=(Code(SN + "salary.rego#salary-own"),),
      notes="This is the example from the classic OPA deck, rewritten in OPA 1.x syntax."),
    S("code", "Worked example: …and their reports",
      bullets=("data.managers = {\"bob\": [\"alice\", \"fred\"], \"alice\": [\"fred\"]}",),
      code=(Code(SN + "salary.rego#salary-managers"),)),
    *quiz(Quiz("Can alice read bob's salary?", Code(SN + "salary.rego#salary-managers"),
               "data.slides.salary.allow", SALARY_FILES,
               {"method": "GET", "path": ["salary", "bob"], "user": "alice"}, expect=True),
          "Worked example: your turn",
          notes="alice is in bob's manager list, so rule 2 matches. bob reading his own: true (rule 1). "
                "dave: false, he is neither bob nor one of bob's managers."),
    S("two_code", "Old syntax you'll still see online", old_syntax=True,
      bullets=("What changed in OPA 1.0:", "Rules need if (and contains for sets)",
               "Keywords like in and every need no import",
               "Modern style (older forms still work):", ":= and == instead of =",
               "x in list instead of list[_]"),
      code=(Code(SN + "old_syntax.rego.txt#old-managers", "Before OPA 1.0 (2018 blog posts)"),
            Code(SN + "salary.rego#salary-managers", "OPA 1.x (today)"))),
    *quiz(Quiz("dave is an engineer: he can work on repos and tickets.\n"
               "He asks to approve a payment. What does OPA say?",
               Code("labs/02-rbac/policy.rego#rbac-allow"), "data.lab02.rbac.allow",
               ("labs/lib", "labs/02-rbac/policy.rego"),
               {"user": "dave", "action": "payments:approve"}, expect=False),
          "Quiz 1: RBAC", notes="dave is an engineer; payments:approve belongs to payments-approver."),
    *quiz(Quiz("dave is a contractor. It's 19:00. Is it within working hours?",
               Code("labs/03-abac/policy.rego#abac-hours"), "data.lab03.abac.within_working_hours",
               ("labs/lib", "labs/03-abac/policy.rego"),
               {"user": "dave", "context": {"hour": 19}}, expect="undefined"),
          "Quiz 2: ABAC",
          notes="Undefined, not false: neither rule matches and there is no default. "
                "allow still ends up false, because allow has a default."),
    S("table", "Cheat sheet", bullets=(
        "You see | It means",
        "package payments | the policy's name, also its URL path",
        "default allow := false | the answer when no rule matches",
        "allow if { a; b } | allow is true when a AND b are both true",
        "allow if {a}  allow if {b} | two rules: allow is true when either matches (OR)",
        "input.user | part of the request being asked about",
        "data.managers | what OPA already knows: roles, org chart",
        "some x in list | try every x in the list",
        "no match, no default | undefined: the app must treat it as deny",
    ), notes="Leave this up during the demos if people want a reference."),

    # ---------------------------------------------------------------- 0:35
    S("section", "IAM demos", bullets=("From token to decision",)),
    S("diagram", "Trust begins before the OPA call", diagram="trust_inputs",
      bullets=("Verify signature, expiry, issuer and audience first: in the gateway, or in the policy.",
               "Take the user from the verified token, never from a header or the request body."),
      notes="This is exactly lab 04 (next slide, demo 2): the app forwards the raw token and the action; "
            "the policy verifies signature, expiry, issuer and audience (tokens.verify), then maps the "
            "token's groups to permissions with data.org. The alternative is to verify in the gateway and "
            "send claims; then OPA must trust the gateway. Either way: input is a claim, not a fact. "
            "Also ask: how fast do leavers and group changes reach OPA?"),
    S("code", "Decide from a signed token",
      bullets=("Verify signature, expiry, issuer, audience; then check the groups",),
      code=(Code("labs/04-jwt-claims/policy.rego#jwt-allow"),), demo=2),
    S("bullets", "Same policy, two identity providers", bullets=(
        "Okta-style and NetIQ-style tokens carry groups in different claims",
        "One file (labs/lib/identity.rego) turns both into the same identity",
        "Every policy uses that identity, so decisions are identical",
        "IAM takeaway: change identity providers without rewriting rules",
    ), demo=3),

    # ---------------------------------------------------------------- 0:43
    S("section", "AI authorization", bullets=("Agents are a new kind of identity",)),
    S("diagram", "AI agents act on behalf of people", diagram="agent_delegation",
      bullets=("Risk: the confused deputy, an agent doing for you what you may not do yourself.",
               "The common pattern: tool calls pass a gateway that asks OPA about user and agent."),
      notes="Matches lab 07 and demo 5. The agent never calls the tool directly. Its tool call carries "
            "the user's token (or a delegated one) and the agent's identity (X-Agent-Id in our demo app). The gateway, often an MCP server or API gateway, "
            "asks OPA, and OPA allows only what both the agent and the user may do. High-risk tools such "
            "as payments.create_transfer also need approval by a different person. Next slide: that rule."),
    S("code", "Effective rights = agent ∩ user",
      bullets=("Simplified from lab 07: the agent never adds rights",),
      code=(Code(SN + "agent.rego#agent-effective"),), demo=5),
    S("bullets", "RAG: filter what the AI can retrieve", bullets=(
        "The assistant may only use documents the user is cleared to see",
        "OPA checks each retrieved document against the user (lab 08)",
        "Partial evaluation can turn the policy into a search filter",
    )),
    S("bullets", "Live: the app has no authorization code", bullets=(
        "Edit the policy: behavior changes, nothing is redeployed",
        "Stop OPA: the app fails closed",
        "IAM takeaway: one policy engine for humans, services and AI agents",
    ), demo=7),

    # ---------------------------------------------------------------- 0:52
    S("section", "Policy as code and audit", bullets=("Reviewable, testable, auditable",)),
    S("bullets", "Access rules, tested like code", bullets=(
        "Every policy in this repo has tests, including attacks",
        "  expired, tampered and untrusted-issuer tokens",
        "CI runs them on every change; changes go through code review",
    ), demo=8),
    S("bullets", "Every decision is logged", bullets=(
        "Decision logs: input, result, policy version, decision ID",
        "Ship them to the SIEM: who was allowed what, and why",
        "Mask tokens and secrets before logging (system.log.mask)",
        "IAM takeaway: access rules become auditable artifacts",
    ), notes="Point out that the demo log contains the raw token. In production, mask it."),
    S("diagram", "Who owns each piece?", diagram="ownership",
      bullets=("Exercise: pick one real access decision in our environment. Who owns each piece?",),
      notes="Let the room pick a real request (an app behind Okta, an OpenText-managed role). "
            "Write down the policy owner, the enforcement point, the trusted data source, "
            "and what happens when OPA is down. OPA doesn't replace the IdP or IGA: it consumes what they produce."),

    S("diagram", "Same engine, other places", diagram="use_cases",
      bullets=("Same Rego, same engine. Only the input changes.",),
      notes="Skippable if short on time. Gatekeeper: OPA as a Kubernetes admission controller "
            "(open-policy-agent/gatekeeper). Envoy: the opa-envoy-plugin answers Envoy's external "
            "authorization (ext_authz) check. Conftest: runs Rego tests against Terraform plan JSON, "
            "Kubernetes YAML and other config in CI."),
    S("bullets", "Tools for writing and distributing policy", bullets=(
        "Rego Playground: try a policy on sample JSON in the browser",
        "Regal: the Rego linter, finds mistakes in your editor",
        "Conftest: test Terraform plans and Kubernetes files in CI",
        "OPA Control Plane (OCP): build and publish policy bundles",
    ), notes="Skippable if short on time. Playground: play.openpolicyagent.org. "
             "Regal: openpolicyagent.org/projects/regal. "
             "OCP: openpolicyagent.org/docs/ocp; it moved from Styra into the CNCF OPA GitHub "
             "organization after August 2025, and it is still young (0.x releases)."),

    # ---------------------------------------------------------------- 0:56
    S("section", "Q&A", bullets=("Questions?",)),
    S("bullets", "Resources", bullets=(
        "Docs: openpolicyagent.org/docs",
        "Try it in the browser: play.openpolicyagent.org",
        "Linter: Regal (openpolicyagent.org/projects/regal)",
        "This talk's labs and demos: the opa-resources repo",
    ), notes="Icons: Lucide (lucide.dev, ISC) and the OPA logo (CNCF artwork); see talk/slides/icons/LICENSE.md.\n"
             "Video referenced on two slides: Anders Eknert, 'Zero Trust API Authorization with Open Policy "
             "Agent', Nordic APIs Platform Summit 2023, https://www.youtube.com/watch?v=Yo5OTz92l1Y\n"
             "Seed questions if the room is quiet:\n"
             "Does OPA replace Okta / OpenText? No. They authenticate and manage identities; OPA decides.\n"
             "Where does the data come from? Token claims, plus data pushed or pulled into OPA (bundles), "
             "for example org data exported from the IGA.\n"
             "Performance? Decisions are in memory and typically sub-millisecond, next to the app.\n"
             "Who writes policies? Security and IAM define the rules, app teams integrate, "
             "everything is reviewed in pull requests.\n"
             "What about AI agents with real LLMs? Same policy. The LLM only picks which tool to request."),
)
