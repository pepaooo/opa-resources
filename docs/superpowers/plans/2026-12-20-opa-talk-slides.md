# OPA Talk Slides Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Python script that generates the OPA talk's PowerPoint deck from content and tested Rego snippets in the repo, for a 60-minute core with hidden 90-minute extension slides.

**Architecture:** `talk/slides/` holds small single-purpose modules: snippet loading and `opa eval`, demo-script parsing, Rego highlighting, a slide data model, a renderer (python-pptx), the content module, a CLI and an output checker. Code on slides is pulled from region-marked lab files or tested teaching snippets at build time; quiz answers come from running OPA.

**Tech Stack:** Python 3.12+, python-pptx (pinned), stdlib `unittest`, OPA 1.23.0 CLI.

**Spec:** `docs/superpowers/specs/2026-12-20-opa-talk-slides-design.md`

## Global Constraints

- OPA 1.23.0, the version already pinned in CI and `labs/00-setup`.
- Only new Python dependency: `python-pptx`, pinned in `talk/slides/requirements.txt`. Tests use stdlib `unittest` (the repo convention, see `demo/app/test_app.py`).
- Code slides: at most **15 lines**, code font at least **18 pt**, monospace.
- No slide shows pre-1.0 Rego except the one labeled old-syntax slide.
- Works offline. Opens in PowerPoint and Keynote. 16:9.
- All people, tokens and companies stay fictional.
- `talk/slides/out/` and `talk/slides/.venv/` are gitignored; the `.pptx` is not committed.
- All paths resolve from the repo root (`REPO = Path(__file__).resolve().parents[2]`), so the build works from any cwd.
- Default build is `--length 60`. Extension slides are hidden (`show="0"`) at 60 and shown at 90.
- `scripts/test.sh` and `.github/workflows/opa-test.yml` keep passing.

## Review Focus

1. **A code line too wide for the slide** at 18 pt: expect the build to fail naming the slide and line, not silently overflow. Limit: 64 characters per line (test in Task 5).
2. **`opa` not on PATH, or `opa eval` errors**: expect the build to stop with a message naming the quiz and OPA's stderr, never an empty answer slide (test in Task 2).
3. **A quiz query whose result is undefined**: expect the answer slide to say `undefined` (a teaching point), not crash (test in Task 2).
4. **A template missing a mapped layout name**: expect an error listing the template's available layout names (test in Task 5).
5. **Running the build from another directory** (e.g. `cd talk && python slides/build.py`): expect the same output (test in Task 8).

---

## File Structure

| File | Responsibility |
|---|---|
| `talk/slides/snippets/salary.rego` (+ `_test.rego`) | Reference deck's salary policy, modern syntax |
| `talk/slides/snippets/andor.rego` (+ `_test.rego`) | AND/OR quiz trap |
| `talk/slides/snippets/old_syntax.rego.txt` | Pre-1.0 salary policy (OPA 1.x must reject) |
| `talk/slides/snippets/salary_data.json` | `{"managers": ...}` for quiz/eval only |
| `talk/slides/snippets.py` | `load_code`, `opa_eval` |
| `talk/slides/demos.py` | Parse `talk/demo-script.md` |
| `talk/slides/highlight.py` | Rego tokenizer for coloring |
| `talk/slides/model.py` | Dataclasses + `quiz()` helper |
| `talk/slides/render.py` | python-pptx rendering, layouts, diagrams |
| `talk/slides/content.py` | `SLIDES` data only |
| `talk/slides/build.py` | CLI |
| `talk/slides/check.py` | Verify a built deck |
| `talk/slides/make.sh` | venv + build both lengths + check |
| `talk/slides/tests/test_*.py` | unittest per module |
| `talk/slides/README.md` | How to build, flags, template |
| Modify: region comments in `labs/02-rbac/policy.rego`, `labs/03-abac/policy.rego`, `labs/04-jwt-claims/policy.rego`, `labs/06-separation-of-duties/policy.rego`, `labs/07-ai-agent-tools/policy.rego` | Comment-only markers |
| Modify: `scripts/test.sh`, `.github/workflows/opa-test.yml`, `.gitignore`, `talk/outline.md`, `STUDY-PLAN.md:67`, `README.md` (Talk section) | Integration and docs |

Task order puts everything needed for the 60-minute core first (Tasks 1–8). Tasks 9–10 are extension and docs and can follow after the talk if time is short.

---

### Task 1: Teaching snippets with tests

**Files:**
- Create: `talk/slides/snippets/salary.rego`, `salary_test.rego`, `andor.rego`, `andor_test.rego`, `old_syntax.rego.txt`, `salary_data.json`
- Modify: `scripts/test.sh`

**Interfaces:**
- Produces: package `slides.salary` with `allow` (reads `input.method`, `input.path`, `input.user`, `data.managers`); package `slides.andor` with `allow`; the files above at those exact paths.

- [ ] **Step 1: Write `salary.rego`** exactly as verified on 2026-12-20 (two `allow if` rules: own salary via `input.path == ["salary", input.user]`; managers via `some employee`, `input.path == ["salary", employee]`, `input.user in data.managers[employee]`; `default allow := false`). Comments in the file mark the two rules `# region: salary-own` / `# region: salary-managers` … `# endregion`, plus `# region: salary-full` around the whole body after `package`.

- [ ] **Step 2: Write `salary_test.rego`** (package `slides.salary_test`), with `data.managers` supplied via `with data.managers as {"bob": ["alice", "fred"], "alice": ["fred"]}`:
  - `test_own_salary`: bob GET `["salary","bob"]` → `allow`
  - `test_manager`: alice GET `["salary","bob"]` → `allow`
  - `test_peer_denied`: dave GET `["salary","bob"]` → `not allow`
  - `test_post_denied`: bob POST `["salary","bob"]` → `not allow`

- [ ] **Step 3: Write `andor.rego`** (package `slides.andor`, ≤ 12 lines): `default allow := false`; rule 1 `allow if { input.role == "admin"; input.mfa == true }` (one condition per line); rule 2 `allow if input.role == "auditor"`. Write `andor_test.rego`: admin without MFA → false; auditor without MFA → true; admin with MFA → true.

- [ ] **Step 4: Write `old_syntax.rego.txt`**: the reference deck's slide 36 policy verbatim in v0 style (`package example`, `import data.managers`, two `allow = true { ... }` rules using `=` and `managers[employee_id][_]`). Write `salary_data.json` with the managers object above.

- [ ] **Step 5: Extend `scripts/test.sh`**: add `talk/slides/snippets` to the `find` that builds `REGO`; after `opa test`, add:
  ```bash
  echo "==> old-syntax slide example (must fail on OPA 1.x, pass with --v0-compatible)"
  OLD=talk/slides/snippets/old_syntax.rego.txt
  TMP=$(mktemp -d); cp "$OLD" "$TMP/old.rego"
  if opa check "$TMP/old.rego" >/dev/null 2>&1; then echo "old syntax unexpectedly accepted"; exit 1; fi
  opa check --v0-compatible "$TMP/old.rego"
  rm -rf "$TMP"
  ```

- [ ] **Step 6: Run** `scripts/test.sh`. Expected: fmt/check clean, the 7 new tests PASS, old-syntax step prints nothing after its header and exits 0.

- [ ] **Step 7: Commit** `git add talk/slides/snippets scripts/test.sh && git commit -m "feat(slides): tested teaching snippets and old-syntax check"`

### Task 2: Snippet loading and OPA evaluation

**Files:**
- Create: `talk/slides/snippets.py`, `talk/slides/tests/test_snippets.py`, `talk/slides/__init__.py` (empty), `talk/slides/tests/__init__.py` (empty)
- Modify (comments only): `labs/02-rbac/policy.rego` (region `rbac-allow`: from `default allow` to end), `labs/03-abac/policy.rego` (region `abac-hours`: the two `within_working_hours` rules; region `abac-allow`: the `allow` rule), `labs/04-jwt-claims/policy.rego` (region `jwt-allow`), `labs/06-separation-of-duties/policy.rego` (region `sod-self-approval`: the "cannot approve your own request" rule), `labs/07-ai-agent-tools/policy.rego` (region `agent-effective`: the `effective_permissions` rule)

**Interfaces:**
- Produces:
  - `REPO: Path` (repo root)
  - `class SnippetError(Exception)`
  - `load_code(ref: str) -> str` — `ref` is `"<repo-relative path>"` (whole file, minus leading comment block and `package`/`import` lines only if the ref has no region) or `"<path>#<region>"` (lines strictly between `# region: <name>` and the next `# endregion`, dedented, marker lines excluded). Raises `SnippetError` naming path and region if the file or region is missing or the region is empty.
  - `opa_eval(query: str, files: Sequence[str], input: dict | None = None) -> Any` — runs `opa eval -f json --stdin-input` (input as JSON on stdin; omit flag when `None`) with `-d REPO/<f>` per file; returns `result[0].expressions[0].value`, or the sentinel string `"undefined"` when `result` is absent/empty. Raises `SnippetError` with OPA's stderr on non-zero exit, and with "opa not found on PATH" if the binary is missing.

- [ ] **Step 1: Write tests** in `test_snippets.py`:
  - `test_whole_file`: `load_code("talk/slides/snippets/andor.rego")` starts with `default allow := false`
  - `test_region`: `load_code("labs/02-rbac/policy.rego#rbac-allow")` contains `allow if input.action in` and no `# region`
  - `test_missing_region`: `load_code("labs/02-rbac/policy.rego#nope")` raises `SnippetError` whose message contains `nope`
  - `test_eval_true`: `opa_eval("data.slides.salary.allow", ["talk/slides/snippets/salary.rego", "talk/slides/snippets/salary_data.json"], {"method": "GET", "path": ["salary", "bob"], "user": "alice"})` is `True`
  - `test_eval_undefined`: `opa_eval("data.slides.salary.nope", ["talk/slides/snippets/salary.rego"])` == `"undefined"`
  - `test_eval_error`: `opa_eval("data.x[", [])` raises `SnippetError`
  - `test_opa_missing`: with `PATH` patched to an empty dir, `opa_eval(...)` raises `SnippetError` containing `opa not found`

- [ ] **Step 2: Run** `python3 -m unittest talk.slides.tests.test_snippets -v` from repo root. Expected: FAIL (module missing).
- [ ] **Step 3: Add region comments to the five lab files**, then implement `snippets.py` with `subprocess.run` (no shell).
- [ ] **Step 4: Run** the tests, then `scripts/test.sh`. Expected: all PASS; `opa fmt --fail` still clean with the new comments.
- [ ] **Step 5: Commit** `git commit -am "feat(slides): load code regions and evaluate with opa"` (include new files with `git add talk/slides`).

### Task 3: Demo-script parser

**Files:**
- Create: `talk/slides/demos.py`, `talk/slides/tests/test_demos.py`

**Interfaces:**
- Produces: `@dataclass(frozen=True) class Demo: number: int; title: str; commands: tuple[str, ...]; say: str; expect: str | None` and `load_demo(number: int, path: Path = REPO / "talk/demo-script.md") -> Demo`. Sections start at `## Demo N: Title`; `commands` are the contents of the section's ```bash blocks (one string per block); `say`/`expect` are the text after `**Say:**`/`**Expect:**` with surrounding quotes stripped. Raises `SnippetError` (from `snippets`) if the demo or its Say line is missing.

- [ ] **Step 1: Write tests**: `load_demo(3).title == "Same policy, two providers (lab 05)"`; `load_demo(3).say` starts with `Same person, two very different tokens`; `load_demo(7).expect is None` and `load_demo(7).say` starts with `The app has no idea`; `load_demo(2).commands` has 1 block containing `io.jwt.decode`; `load_demo(99)` raises `SnippetError`; a temp file with a demo lacking `**Say:**` raises `SnippetError`.
- [ ] **Step 2: Run** `python3 -m unittest talk.slides.tests.test_demos -v`. Expected: FAIL.
- [ ] **Step 3: Implement** with line scanning and `re`.
- [ ] **Step 4: Run** tests. Expected: PASS.
- [ ] **Step 5: Commit** `feat(slides): parse demo script for speaker notes`

### Task 4: Rego highlighter

**Files:**
- Create: `talk/slides/highlight.py`, `talk/slides/tests/test_highlight.py`

**Interfaces:**
- Produces: `tokenize(code: str) -> list[list[tuple[str, str]]]` — one list per line of `(kind, text)`; kinds are `"keyword"`, `"comment"`, `"string"`, `"operator"`, `"text"`. Keywords: `package import default if contains some in every not else with as`; operators: `:= == != <= >= < > &`. Concatenating all texts of a line reproduces it exactly. No dependency (my call: Pygments' Rego support is uncertain, and this list is all the slides need).

- [ ] **Step 1: Write tests**: `tokenize('allow if input.x == "a" # hi')[0]` contains `("keyword","if")`, `("operator","==")`, `("string",'"a"')`, `("comment","# hi")`; `"#"` inside a string is not a comment; `"index"` is one `text` token (no `in` keyword match inside identifiers); round-trip text equality on `salary.rego`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** with one regex alternation per kind. **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(slides): minimal rego syntax highlighter`

### Task 5: Model and renderer

**Files:**
- Create: `talk/slides/model.py`, `talk/slides/render.py`, `talk/slides/requirements.txt`, `talk/slides/tests/test_render.py`
- Modify: `.gitignore` (add `talk/slides/out/`, `talk/slides/.venv/`)

**Interfaces:**
- Consumes: `load_code`, `opa_eval`, `SnippetError` (Task 2); `load_demo`, `Demo` (Task 3); `tokenize` (Task 4).
- Produces (`model.py`):
  ```python
  Layout = Literal["title", "section", "bullets", "code", "two_code", "diagram", "quiz_q", "quiz_a"]
  @dataclass(frozen=True)
  class Code: ref: str; caption: str = ""
  @dataclass(frozen=True)
  class Quiz: question: str; code: Code; query: str; files: tuple[str, ...]; input: dict | None = None
  @dataclass(frozen=True)
  class Slide:
      layout: Layout; title: str
      tier: Literal["core", "extension"] = "core"
      bullets: tuple[str, ...] = (); code: tuple[Code, ...] = ()
      diagram: str | None = None; quiz: Quiz | None = None
      demo: int | None = None; notes: str = ""; old_syntax: bool = False
  def quiz(q: Quiz, title: str, tier="core", notes="") -> tuple[Slide, Slide]  # a quiz_q and a quiz_a slide
  ```
- Produces (`render.py`):
  - `LAYOUTS: dict[str, str]` mapping our layout to a template layout name: title→"Title Slide", section→"Section Header", bullets→"Title and Content", all others→"Title Only" (names in python-pptx's default template).
  - `class RenderError(Exception)`
  - `render(slides: Sequence[Slide], out: Path, length: int = 60, template: Path | None = None) -> None` — 16:9 (13.333 × 7.5 in) when no template; extension slides get `slide._element.set("show", "0")` when `length == 60` and an "Extra" text box top-right always; code uses a monospace font (`Menlo`, fallback name `Consolas`) at 18 pt, colored by `tokenize` kind from one `THEME` dict; `quiz_q` shows question + code; `quiz_a` shows the same code plus `opa_eval` result as JSON (or `undefined`); notes = `slide.notes` plus, for `demo`, "Demo N: title", commands, `Say:` and `Expect:`. `diagram` slides call `draw_diagram(slide, name)` (Task 6; until then raise `RenderError("unknown diagram")`).
  - Validation before writing: any code block > 15 lines or any line > 64 chars → `RenderError` naming slide title and offending line; template missing a `LAYOUTS` name → `RenderError` listing available layout names; any `SnippetError` is re-raised as `RenderError` prefixed with the slide title.

- [ ] **Step 1: Write tests** in `test_render.py` (render to a temp dir, reopen with `pptx.Presentation`):
  - `test_hidden_at_60`: a core and an extension bullets slide; at `length=60` the second slide's element has `show="0"`, the first does not; at `length=90` neither does.
  - `test_code_text_matches_source`: a code slide with `Code("talk/slides/snippets/andor.rego")`; the code shape's text equals `load_code(...)`, and some run in it has font size `Pt(18)`.
  - `test_quiz_answer_from_opa`: `quiz(Quiz("Does alice get in?", Code("talk/slides/snippets/salary.rego#salary-full"), "data.slides.salary.allow", ("talk/slides/snippets/salary.rego", "talk/slides/snippets/salary_data.json"), {"method":"GET","path":["salary","bob"],"user":"alice"}), "Quiz")` renders 2 slides; the second contains `true`.
  - `test_undefined_answer`: quiz on `data.slides.salary.nope` renders `undefined`.
  - `test_demo_notes`: bullets slide with `demo=3` has notes containing `Same person, two very different tokens`.
  - `test_long_line_rejected`: a temp `.rego` file with a 70-char line → `RenderError` mentioning the slide title.
  - `test_template_missing_layout`: a template made by saving a `Presentation()` after deleting the "Section Header" layout → `RenderError` containing `Title Slide` (an available name).
- [ ] **Step 2: Create venv and run**: `python3 -m venv talk/slides/.venv && talk/slides/.venv/bin/pip install -r talk/slides/requirements.txt && talk/slides/.venv/bin/python -m unittest talk.slides.tests.test_render -v`. Expected: FAIL (missing modules). Pin the current python-pptx release (`pip index versions python-pptx`) in `requirements.txt`.
- [ ] **Step 3: Implement** `model.py` and `render.py`.
- [ ] **Step 4: Run** all slide tests: `talk/slides/.venv/bin/python -m unittest discover -s talk/slides/tests -t . -v`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(slides): slide model and pptx renderer`

### Task 6: Diagrams

**Files:**
- Modify: `talk/slides/render.py`; Test: `talk/slides/tests/test_render.py`

**Interfaces:**
- Produces: `draw_diagram(slide, name: str) -> None` for `name` in `{"pep_pdp", "idp_opa", "agent_deputy"}`, native shapes and connectors only, theme colors:
  - `pep_pdp`: Request → Service (PEP) → "Query (JSON)" → OPA (PDP) → "Decision (JSON)" back to Service; "Policy (Rego)" and "Data (JSON)" boxes feeding OPA.
  - `idp_opa`: User → Okta / NetIQ ("who you are") → token → App (PEP) → OPA ("what you may do").
  - `agent_deputy`: User → AI agent → Tool, OPA box labeled "allowed = agent ∩ user".
  Unknown name → `RenderError`.
- [ ] **Step 1: Write tests**: for each name, the rendered slide contains shapes whose texts include (`pep_pdp`) "PEP", "PDP", "Rego"; (`idp_opa`) "Okta", "NetIQ", "OPA"; (`agent_deputy`) "agent ∩ user"; and no picture shapes. `draw_diagram(s, "x")` raises `RenderError`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS; render one slide per diagram to `talk/slides/out/diagrams.pptx` for a visual look (Step 4 of Task 8 covers the full visual review).
- [ ] **Step 5: Commit** `feat(slides): native-shape diagrams`

### Task 7: Core content and CLI

**Files:**
- Create: `talk/slides/content.py`, `talk/slides/build.py`, `talk/slides/tests/test_content.py`

**Interfaces:**
- Consumes: `model.*`, `render.render`.
- Produces: `content.SLIDES: tuple[Slide, ...]`; `build.main(argv: list[str] | None = None) -> int` with flags `--length {60,90}` (default 60), `--template PATH`, `--out PATH` (default `REPO/talk/slides/out/opa-talk-<length>.pptx`). Prints the output path and visible slide count; returns 1 and prints the error on `RenderError`.

Content (core tier) follows the spec's "Slide outline (core 60 min)" and "Reading Rego" list in order. Fixed choices:
- Diagrams: `pep_pdp` in "What OPA is", `idp_opa` in "The problem", `agent_deputy` in "AI authZ".
- Code refs: anatomy → `talk/slides/snippets/salary.rego#salary-own`; AND/OR → `andor.rego`; `some … in` → `salary.rego#salary-managers`; `contains` → `labs/06-separation-of-duties/policy.rego#sod-self-approval`; worked example build-up → `salary-own`, then `salary-managers`, then one `quiz()` pair asking "Can alice read bob's salary?" (files `salary.rego` + `salary_data.json`), with the bob and dave cases spoken from the notes; old vs new → `two_code` with `old_syntax.rego.txt` and `salary.rego#salary-full`, `old_syntax=True`; IAM → `labs/04-jwt-claims/policy.rego#jwt-allow`; AI → `labs/07-ai-agent-tools/policy.rego#agent-effective`.
- Quiz items (core): RBAC — `labs/02-rbac/policy.rego#rbac-allow`, query `data.lab02.rbac.allow`, files `("labs/lib", "labs/02-rbac/policy.rego")`, input `{"user": "dave", "action": "payments:approve"}`; ABAC hours — `labs/03-abac/policy.rego#abac-hours` with a contractor at hour 19 (pick a contractor from `labs/lib/org.rego`), query `data.lab03.abac.allow`; AND/OR trap — `andor.rego`, input `{"role": "admin", "mfa": false}`.
- Demo slides: `demo=2`, `3`, `5`, `7`, `8`.
- "OPA today" facts: confirm each against a primary source (openpolicyagent.org, cncf.io, OPA GitHub releases, an official announcement); put the URL in that slide's notes; drop an unconfirmed fact and note it (spec, "Unconfirmed facts").
- "IAM takeaway" lines and Q&A seed questions are carried over from the current `talk/outline.md`.
- Section-divider and title slides use `section`/`title` layouts.

- [ ] **Step 1: Write tests** in `test_content.py`:
  - `test_core_order`: the titles of `section` slides, in order, are `The problem`, `What OPA is`, `Reading Rego`, `IAM demos`, `AI authorization`, `Policy as code and audit`, `Q&A`.
  - `test_every_ref_loads`: every `Code.ref` in `SLIDES` loads via `load_code` without error.
  - `test_one_old_syntax_slide`: exactly one slide has `old_syntax=True`.
  - `test_demo_numbers`: demos referenced by core slides == `{2, 3, 5, 7, 8}`.
  - `test_build_cli`: `build.main(["--out", tmp/"d.pptx"])` returns 0 and the file exists.
- [ ] **Step 2: Run** → FAIL. **Step 3: Write `content.py` and `build.py`.** **Step 4: Run** all slide tests → PASS.
- [ ] **Step 5: Commit** `feat(slides): core 60-minute content and build CLI`

### Task 8: Output check, make script, CI

**Files:**
- Create: `talk/slides/check.py`, `talk/slides/make.sh`, `talk/slides/tests/test_check.py`
- Modify: `.github/workflows/opa-test.yml` (`policies` job)

**Interfaces:**
- Consumes: `content.SLIDES` (already flat: `quiz()` returns two slides, so slide N in the deck is `SLIDES[N]`), `load_code`.
- Produces: `check(path: Path, length: int) -> list[str]` (empty = OK), CLI `python -m talk.slides.check PATH --length N` exits 1 and prints errors. Checks: total slide count == `len(SLIDES)`; visible count == core count at 60 and total at 90; each code slide's text equals its `load_code` source; no slide except the `old_syntax` one contains `= true {` or a line matching `^\s*[a-z_]\w*\s*\{\s*$`; every slide with `demo` has non-empty notes.

- [ ] **Step 1: Write tests**: `check` on a fresh build at 60 and at 90 returns `[]`; after editing one code shape's text in a saved copy, `check` returns one error naming that slide; `test_other_cwd`: running `python <REPO>/talk/slides/build.py --out <tmp>` with `cwd=REPO/"talk"` succeeds and `check` on it returns `[]`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** `check.py`; write `make.sh` (`set -euo pipefail`; create `.venv` if missing; install requirements; run slide unit tests; build 60 and 90; check both; print the two paths).
- [ ] **Step 4: Run** `talk/slides/make.sh`. Expected: tests PASS, two decks built, check prints no errors. If `soffice` is on PATH, render the 90 deck to PDF (`soffice --headless --convert-to pdf`) and look at every page; otherwise ask the owner to open `talk/slides/out/opa-talk-60.pptx` in PowerPoint or Keynote — their review is part of done.
- [ ] **Step 5: CI**: in the `policies` job after `scripts/test.sh`, add a step `run: talk/slides/make.sh`. Push is the owner's call; verify locally with `scripts/test.sh && talk/slides/make.sh`.
- [ ] **Step 6: Commit** `feat(slides): output checks, make script and CI step`

### Task 9: Extension slides

**Files:**
- Modify: `talk/slides/content.py`, `talk/slides/tests/test_content.py`

Content (tier `extension`), each placed after its related core section, per the spec's "Extension slides" list: ABAC read-along (`labs/03-abac/policy.rego#abac-allow`), SoD read-along (`#sod-self-approval`) with `demo=4`; RAG demo with partial evaluation `demo=6`; "Where data comes from: bundles"; use cases (Gatekeeper, conftest, Envoy ext_authz) as bullet slides with at most one short snippet each, stored as tested files under `talk/slides/snippets/`; tooling (`opa test`, `opa fmt`, Regal, VS Code extension, Playground); extra Q&A.

- [ ] **Step 1: Extend tests**: demos referenced by extension slides == `{4, 6}`; every extension slide follows a core slide of the same section (no extension slide before the first section divider); `check` passes at 60 and 90.
- [ ] **Step 2: Run** → FAIL. **Step 3: Add content** (and any new snippet `.rego` + tests). **Step 4: Run** `scripts/test.sh && talk/slides/make.sh` → PASS.
- [ ] **Step 5: Commit** `feat(slides): 90-minute extension slides`

### Task 10: Agenda and docs

**Files:**
- Modify: `talk/outline.md`, `STUDY-PLAN.md:67-76`, `README.md` (Talk section)
- Create: `talk/slides/README.md`

- [ ] **Step 1: Rewrite `talk/outline.md`** to match the deck's sections and times (core table plus an "Extension (+30 min)" list), keeping its IAM takeaways and seed Q&A, and linking `talk/slides/README.md`.
- [ ] **Step 2: Update `STUDY-PLAN.md`**: line 67 becomes "Build the slides: `talk/slides/make.sh`"; timing references say 60 (core) / 90 (with extension).
- [ ] **Step 3: Write `talk/slides/README.md`**: build command, `--length`, `--template` and the `LAYOUTS` table to edit for the company template, where snippets come from and how to add a region, what `check` verifies.
- [ ] **Step 4: Update `README.md`** Talk section with a `talk/slides/` bullet.
- [ ] **Step 5: Verify** every relative link in the four files resolves (`ls` each target). Run `scripts/test.sh && talk/slides/make.sh` → PASS.
- [ ] **Step 6: Commit** `docs(talk): agenda follows the generated deck`
