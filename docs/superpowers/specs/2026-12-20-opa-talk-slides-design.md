# OPA Talk Slides — Design

Date: 2026-12-20
Status: Approved 2026-12-20

## Intent and why

The repo owner is giving a talk on Open Policy Agent (OPA) to coworkers on their
cybersecurity team, whose work is mainly IAM (OpenText/NetIQ, Okta). The session
lasts **60 to 90 minutes**. The repo already has the talk's agenda
([talk/outline.md](../../../talk/outline.md)), the demo commands
([talk/demo-script.md](../../../talk/demo-script.md)), fallback recordings and
nine labs. **It has no slides.** This project produces them.

The owner found a reference deck (`references/Open Policy Agent.pdf`). It dates
from late 2018 and is out of date:

- Its Rego uses pre-1.0 syntax (`allow = true { input.method = "GET" ... }`).
  OPA 1.23 rejects it: "`if` keyword is required before rule body".
- Its facts are stale: CNCF Sandbox, 1.6K stars, a roadmap for Nov 2018 to Feb 2019.

Audience goal, in the owner's words: **"Awareness mostly, but I want them to read
basic Rego."** People should leave knowing where OPA fits next to the IdP and IGA,
and able to read a simple policy and predict its answer.

## Goals

1. A PowerPoint deck (`.pptx`) built by a script from content kept in the repo.
2. It works for both lengths. A 60-minute **core**, plus **extension** slides that
   bring it to about 90 minutes. One build flag controls which slides show.
3. A ~20-minute **"Reading Rego"** segment in the core. It teaches reading, not
   writing.
4. Every Rego snippet on a slide comes from a file that `opa check` validates and
   that has tests. A slide can't show broken or old-style code.
5. The company template can be applied later by re-running the build. No slides
   are rebuilt by hand.
6. Speaker notes on demo slides are taken from `talk/demo-script.md`, which stays
   the single source for demo commands and talking points.

## Non-goals

- Applying the company template now. The owner will supply it later; this project
  only builds the hook for it (see Template).
- Changing the demos, labs or the Compose stack. They exist and are tested.
- Google Slides export. A `.pptx` imports into Google Slides if needed.
- Teaching people to *write* Rego, or a hands-on lab during the session.

## Anti-goals (failure even if it "works")

- Any slide shows pre-1.0 Rego syntax, except the one slide that labels it
  "old syntax you'll see in older blog posts" next to the modern version.
- A slide's code or quiz answer disagrees with what OPA actually outputs.
- The deck needs the network to present.
- It reads as a vendor pitch (for OPA, Okta or OpenText).
- Walls of text. Code slides show 15 lines or fewer, in a font large enough to
  read from the back of a meeting room (at least 18 pt for code).

## Constraints

- Present from a laptop, offline. Opens in PowerPoint and Keynote.
- OPA 1.23.0 (already the repo's pinned version, locally and in CI).
- Python 3 is available. `python-pptx` is not installed yet.
- `scripts/test.sh` and the GitHub Actions workflow must keep passing.
- All people, tokens and companies stay fictional (repo rule).

## Approaches considered

| | Approach | Trade-off |
|---|---|---|
| **A (chosen)** | Python script generates the `.pptx` from content and tested snippet files in the repo | Code is always correct and the template swap is a re-run. Text is edited in the content file, not by dragging boxes. Hand edits to the output are overwritten on rebuild. |
| B | Markdown + Pandoc with a reference deck | Easiest to edit. Weak layout control: diagrams and side-by-side old/new code are hard to do well, and code highlighting in .pptx is limited. |
| C | Build the .pptx once, then edit by hand | Fastest first version. Code can drift from the labs, and the template becomes a manual job. |

The owner picked **A**, because the talk depends on correct code and a template
change is coming.

## The design

### Layout in the repo

```
talk/slides/
  build.py            # renders content -> .pptx
  content.py          # the slides: titles, bullets, notes, snippet refs (data only)
  snippets/           # teaching snippets that aren't in the labs
    *.rego            # e.g. salary example, quiz items
    *_test.rego       # tests for them
    old_syntax.rego.txt   # the pre-1.0 example (not loadable by OPA 1.x on purpose)
  requirements.txt    # python-pptx, pinned
  README.md           # how to build, flags, how to apply a template
  out/                # build output (gitignored)
```

My calls, open to change:
- Content lives in a Python data module, so there's no extra YAML dependency.
  `build.py` holds the rendering code and `content.py` holds only data.
- The generated `.pptx` is **not committed**. It's a build output, and committing
  it would add a binary diff on every change.

### Snippets: how code gets on a slide

- **From the labs:** a slide refers to a named region in a lab file. Regions are
  marked with comments only (`# region: rbac-allow` … `# endregion`), so the
  policy code doesn't change. The build fails if a region is missing or empty.
- **Teaching-only snippets** (the salary example, quiz items) live in
  `talk/slides/snippets/` and have their own tests. Add `talk/slides/snippets` to
  the `.rego` set in `scripts/test.sh`, so `opa fmt`, `opa check --strict` and
  `opa test` cover them.
- **The old-syntax example** is stored as `.rego.txt` so the normal test run
  doesn't load it. A test step checks that OPA 1.x **rejects** it and that
  `opa check --v0-compatible` accepts it. That proves the slide's point.
- **Quiz answers come from OPA.** Each quiz item has a snippet, an input and data.
  The build runs `opa eval` and puts the real result on the answer slide. The
  build needs `opa` on PATH.
- Code is drawn in a monospace font with Rego keywords highlighted (`package`,
  `import`, `default`, `if`, `contains`, `some`, `in`, `every`, `not`, `:=`,
  `==`, comments and strings). Highlighting approach is left to the builder.
  Pygments may have a Rego lexer; if not, a small keyword highlighter is enough.

### Demo slides and speaker notes

- A demo slide names a demo from `talk/demo-script.md` ("Demo 3"). The build pulls
  that demo's commands and its **Say:** and **Expect:** lines into the slide's
  speaker notes. The slide itself shows only the one-line point and maybe the key
  command.
- Other slides carry notes written in `content.py`.

### Core vs extension

- Each slide in `content.py` is tagged `core` or `extension`.
- `build.py --length 60` marks extension slides **hidden** (PowerPoint's own
  "Hide slide"), so they stay in the file and can be unhidden live.
  `--length 90` shows them all. The default is 60.
- Extension slides carry a small "Extra" marker in a corner.

### Template

- `build.py --template path/to/company.pptx` opens the company file as the base
  and uses its slide layouts. The layouts the deck needs (title, section, bullets,
  code, two-column, diagram) are mapped to template layout names in one small
  table in `build.py`. That table is the only thing to adjust when the real
  template arrives.
- Without `--template`, the build uses a plain, neutral built-in look: white
  background, one accent color, sans-serif text, and a monospace font for code.

### Diagrams

Drawn with native shapes, not images, so they take the template's fonts and
colors. Diagrams needed:
1. **Request → service (PEP) → query → OPA (PDP) → decision**, with policy (Rego)
   and data (JSON) feeding OPA. Redrawn from the reference deck.
2. **The IdP proves who you are; OPA decides what you may do.** Okta/NetIQ → token
   → app → OPA.
3. **The AI agent as a deputy:** user → agent → tool, with OPA checking agent ∩ user.

### Slide outline (core 60 min)

Times are targets. The builder may merge or split slides, but should keep the
order and the time per section.

| Time | Section | Slides (approx.) |
|---|---|---|
| 0:00 | Title, agenda | 2 |
| 0:02–0:08 | **The problem:** authN vs authZ; authZ scattered as if/else in apps (a short code example); where Okta/NetIQ sit; PEP/PDP | 4 |
| 0:08–0:15 | **What OPA is:** diagram 1; input and output are any JSON; where it runs (sidecar, service, library); **OPA today** (CNCF graduated 2021, OPA 1.0 in Dec 2024, core maintainers now at Apple); policies are files, so Git, review, tests | 5 |
| 0:15–0:35 | **Reading Rego:** see below | ~14 |
| 0:35–0:43 | **IAM demos:** decide from a token (lab 04, Demo 2); same policy, two IdPs (lab 05, Demo 3) | 3 |
| 0:43–0:52 | **AI authZ:** agents as non-human identities, the confused deputy (lab 07, Demo 5); RAG filtering in one slide; live Compose demo (Demo 7) | 4 |
| 0:52–0:56 | **Policy as code and audit:** tests and CI (Demo 8); decision logs (mask tokens in production) | 2 |
| 0:56–1:00 | Q&A with seed questions in the notes; resources (docs, Playground, this repo) | 2 |

**Reading Rego (0:15–0:35)**, in order:
1. Anatomy of a policy: `package`, `import`, `default allow := false`, `allow if { … }`.
2. Undefined vs false, and why `default` makes "no" explicit.
3. Lines inside a body are **AND**.
4. Several rules with the same name are **OR**.
5. `input` (the request) vs `data` (what OPA knows).
6. `some … in …`: looking through collections.
7. `contains`: rules that build sets (e.g. a set of deny reasons, lab 06 style).
8. Functions (`is_finance(u) if …`).
9. Worked example, the reference deck's salary policy in modern Rego, built up over
   3–4 slides: own salary, then managers via `data.managers`, then evaluate for
   alice, bob and dave.
10. **"Old syntax you'll still see online":** old and new side by side, with the
    three changes called out (`if`, `contains`, `:=`/`==` instead of `=`).
11. Quiz: three "what does this return?" items, each a question slide followed by
    an answer slide. Use the RBAC rule (lab 02), the ABAC contractor-hours rule
    (lab 03) and one AND/OR trap.
12. One cheat-sheet slide summarizing 1–8 (useful as a handout).

### Extension slides (+ up to 30 min)

- Read-along: lab 03 ABAC in full, and lab 06 SoD reasons.
- Separation-of-duties demo (Demo 4) and RAG demo with partial evaluation (Demo 6).
- Where data comes from: bundles, pushing IGA/org data to OPA.
- Use cases beyond apps (awareness only, short snippets): Kubernetes admission
  (Gatekeeper), Terraform plan checks (conftest), Envoy external authorization.
- Tooling: `opa test`, `opa fmt`, Regal (linter), the VS Code extension, the
  Playground.
- Extra Q&A.

### Verification

- `python talk/slides/build.py` and `--length 90` both succeed, offline, with OPA
  1.23 on PATH.
- A check script reopens the output with `python-pptx` and asserts: slide count per
  length, every code slide's text matches its source file region, no slide outside
  the labeled old-syntax slide contains `= true {` or a rule body without `if`,
  and every demo slide has non-empty notes.
- Render the deck to images for a visual look if LibreOffice is available.
  Otherwise the owner opens it in PowerPoint or Keynote, and that review is part of
  done.
- `scripts/test.sh` passes with the new snippets included. CI gets a step that
  installs `requirements.txt` and runs the build and check.

## Facts to double-check before the talk

The builder confirms these against the OPA website or release notes and corrects
the slide if any is wrong:
- OPA became a CNCF graduated project in 2021.
- OPA 1.0 was released in December 2024 and made `if`/`contains` mandatory.
- OPA's core maintainers now work at Apple (supported by the reference video,
  "OPA Intro & Deep Dive", presented by Apple engineers).

## Which agenda wins

The existing `talk/outline.md` (written 2026-12-06) gives 3 minutes to Rego and
treats separation of duties and the Kubernetes/Terraform use cases as core. This
design gives Rego 20 minutes and moves those two to extension.

My call: **the deck's outline (above) wins.** The build project rewrites
`talk/outline.md` to match it, so the repo has one agenda to rehearse from. Keep
from the old outline its per-section "IAM takeaway" lines (each becomes the last
bullet or note of its section) and its seed Q&A questions (they go in the Q&A
slide's notes). Update `STUDY-PLAN.md` if it refers to agenda timings that changed.

## Unconfirmed facts

My call: if a fact under "Facts to double-check" can't be confirmed from a public
primary source (the OPA website, CNCF, OPA release notes or an official
announcement), **drop it from the slide** and leave a line in the speaker notes
saying it was unconfirmed. Each confirmed fact gets its source URL in the speaker
notes, in case someone asks. "OPA today" states facts only, with no promotion of
any company.

## Left to the builder

- Exact slide wording, the split of sections into slides, colors in the neutral
  look.
- How keywords are highlighted.
- Which exact lab regions to mark, as long as each stays at 15 lines or fewer.
- How the build parses `talk/demo-script.md`. It must fail loudly if a referenced
  demo or its **Say:** line is missing.
