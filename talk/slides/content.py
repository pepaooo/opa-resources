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
    S("section", "The problem", bullets=("Authorization is scattered",)),
    S("bullets", "Authentication vs authorization", bullets=(
        "Authentication: who are you?",
        "  Okta, OpenText / NetIQ: SSO, MFA, identities, groups, tokens",
        "Authorization: what may you do, here, now?",
        "  Usually decided inside each application, in custom code",
        "IAM tools feed authorization. The final decision is often out of our sight.",
    )),
    S("code", "Authorization today: hidden in every app",
      bullets=("Hard-coded group names, magic numbers, one copy per app",),
      code=(Code(SN + "scattered_authz.py.txt"),),
      notes="Ask: who can approve payments, and where is that decided? Usually: in many places, "
            "in code we never review. Inconsistent, hard to audit, slow and risky to change."),
    S("diagram", "Where our tools sit", diagram="idp_opa",
      bullets=("The identity provider proves who you are. OPA decides what you may do.",)),
    S("bullets", "Enforce here, decide there", bullets=(
        "PEP, policy enforcement point: the app or gateway asks, then obeys",
        "PDP, policy decision point: a policy engine answers",
        "Same idea as XACML, with JSON and code instead of XML",
        "IAM takeaway: authorization logic is IAM's business too",
    )),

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
    S("bullets", "Where it runs", bullets=(
        "Sidecar or host daemon next to the app, a central service, or a Go library",
        "Policy and data are held in memory",
        "  Decisions are typically well under a millisecond, with no external calls during evaluation",
        "Management APIs",
        "  Bundles: push policy and data to OPA",
        "  Status and decision logs: report back what was decided",
    )),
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
    S("bullets", "Policies are just files", bullets=(
        "Stored in Git, changed through pull requests",
        "Unit tested (opa test), formatted (opa fmt), linted (Regal)",
        "Deployed as bundles, versioned like any code",
        "IAM takeaway: OPA doesn't replace your IdP or IGA. It consumes what they produce.",
    )),

    # ---------------------------------------------------------------- 0:15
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
      notes="Admin needs MFA; auditor does not. We'll quiz this in a minute."),
    S("bullets", "input vs data", bullets=(
        "input: the request, sent with each question",
        "  who is asking, what action, which resource, context (time, device)",
        "data: what OPA already knows",
        "  roles, org chart, resource owners, often exported from the IGA",
        "  loaded with bundles, refreshed in the background",
    )),
    S("code", "some … in: search a collection",
      bullets=("Is there an employee whose manager list contains the caller?",),
      code=(Code(SN + "salary.rego#salary-managers"),),
      notes="some employee declares a variable; OPA tries every value that makes the lines true."),
    S("code", "contains: a rule that builds a set",
      bullets=("Each matching rule adds a reason. An empty set means no objections.",),
      code=(Code("labs/06-separation-of-duties/policy.rego#sod-self-approval"),),
      notes="This is from the separation-of-duties lab: frank can't approve his own payment."),
    S("code", "Functions",
      bullets=("Called like is_finance(\"carol\"); true when the body is true",),
      code=(Code("labs/01-rego-basics/policy.rego#basics-function"),)),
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
          "Worked example",
          notes="alice is in bob's manager list, so rule 2 matches. bob reading his own: true (rule 1). "
                "dave: false, he is neither bob nor one of bob's managers."),
    S("two_code", "Old syntax you'll still see online", old_syntax=True,
      bullets=("What changed in OPA 1.0:", "Rules need if (and contains for sets)",
               "Keywords like in and every need no import",
               "Modern style (older forms still work):", ":= and == instead of =",
               "x in list instead of list[_]"),
      code=(Code(SN + "old_syntax.rego.txt#old-managers", "Before OPA 1.0 (2018 blog posts)"),
            Code(SN + "salary.rego#salary-managers", "OPA 1.x (today)"))),
    *quiz(Quiz("dave asks to approve a payment. What does OPA say?",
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
    *quiz(Quiz("An admin without MFA asks. What does OPA say?", Code(SN + "andor.rego"),
               "data.slides.andor.allow", (SN + "andor.rego",), {"role": "admin", "mfa": False},
               expect=False),
          "Quiz 3: AND / OR", notes="Rule 1 fails on the MFA line; rule 2 is for auditors. Default: false."),
    S("bullets", "Cheat sheet", bullets=(
        "package x.y: the policy's name; default r := v: the fallback answer",
        "r if { a; b }: r is true when a AND b are true",
        "Two rules named r: r is true when either matches (OR)",
        "input: the request · data: what OPA knows",
        "some x in coll: search · s contains v if {…}: build a set",
        "f(x) if {…}: a function · no match and no default: undefined",
    )),

    # ---------------------------------------------------------------- 0:35
    S("section", "IAM demos", bullets=("From token to decision",)),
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
    S("diagram", "AI agents act on behalf of people", diagram="agent_deputy",
      bullets=("Risk: the confused deputy, an agent doing for you what you may not do yourself",)),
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

    # ---------------------------------------------------------------- 0:56
    S("section", "Q&A", bullets=("Questions?",)),
    S("bullets", "Resources", bullets=(
        "Docs: openpolicyagent.org/docs",
        "Try it in the browser: play.openpolicyagent.org",
        "Linter: Regal (openpolicyagent.org/projects/regal)",
        "This talk's labs and demos: the opa-resources repo",
    ), notes="Seed questions if the room is quiet:\n"
             "Does OPA replace Okta / OpenText? No. They authenticate and manage identities; OPA decides.\n"
             "Where does the data come from? Token claims, plus data pushed or pulled into OPA (bundles), "
             "for example org data exported from the IGA.\n"
             "Performance? Decisions are in memory and typically sub-millisecond, next to the app.\n"
             "Who writes policies? Security and IAM define the rules, app teams integrate, "
             "everything is reviewed in pull requests.\n"
             "What about AI agents with real LLMs? Same policy. The LLM only picks which tool to request."),
)
