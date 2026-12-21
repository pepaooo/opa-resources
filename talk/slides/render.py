"""Render slides to a .pptx with python-pptx."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

from .demos import load_demo
from .highlight import tokenize
from .i18n import LABELS_ES, NEUTRAL, NOTES
from .model import Slide
from .snippets import SnippetError, load_code, opa_eval

MAX_CODE_LINES = 15
MAX_CODE_CHARS = 64
CODE_PT = 20  # single-column code
QUESTION_MAX = 64  # chars per quiz question line at 24pt bold
TWO_CODE_PT = 18  # old-vs-new slide (narrower boxes)
MAX_TITLE_CHARS = 48
TITLE_PT = 34

# Our layout -> layout name in the template. Edit this when the company
# template arrives; the names below are python-pptx's default template.
LAYOUTS = {
    "title": "Title Slide",
    "section": "Section Header",
    "bullets": "Title and Content",
    "code": "Title Only",
    "two_code": "Title Only",
    "diagram": "Title Only",
    "quiz": "Title Only",
    "table": "Title Only",
}

# Layouts in the Optima LatAm template: a light cover, a light chapter page, and a
# white page with only the small logo (bottom right) for everything else (our own design on top).
OPTIMA_LAYOUTS = {k: "1_SinContenido02" for k in LAYOUTS}
OPTIMA_LAYOUTS.update({"title": "TituloPresentacion03", "section": "EntradaCapitulo02"})
# Placeholder idx for (title, subtitle) on the template's cover and chapter layouts.
OPTIMA_SLOTS = {"TituloPresentacion03": (10, 11), "EntradaCapitulo02": (10, 2)}

# The Optima content layout has its logo in the bottom-right corner (x >= 11.1in, y >= 6.4in):
# while it is in use, captions and tables stay out of that corner.
_LOGO_CORNER = False

# Diagram labels are translated while a diagram is drawn; unknown labels are collected here.
_LABELS: dict[str, str] | None = None
MISSING_LABELS: set[str] = set()

THEME = {
    "accent": RGBColor(0x1F, 0x5F, 0xAD),
    "text": RGBColor(0x22, 0x22, 0x22),
    "muted": RGBColor(0x6B, 0x72, 0x80),
    "code_bg": RGBColor(0xF4, 0xF6, 0xF8),
    "keyword": RGBColor(0x1F, 0x5F, 0xAD),
    "comment": RGBColor(0x6B, 0x72, 0x80),
    "string": RGBColor(0x0B, 0x7A, 0x3E),
    "operator": RGBColor(0xB4, 0x3C, 0x00),
    "true": RGBColor(0x0B, 0x7A, 0x3E),
    "false": RGBColor(0xB0, 0x1E, 0x1E),
    "font": "Helvetica Neue",
    "mono": "Menlo",
}


class RenderError(Exception):
    """The deck cannot be built; the message names the slide."""


# ---------- validation ----------

def _code_for(slide: Slide) -> list[str]:
    refs = [c.ref for c in slide.code]
    if slide.quiz:
        refs.append(slide.quiz.code.ref)
    return [load_code(r) for r in refs]


def _validate(slide: Slide) -> None:
    if len(slide.title) > MAX_TITLE_CHARS:
        raise RenderError(f"slide {slide.title!r}: title longer than {MAX_TITLE_CHARS} chars")
    if slide.layout == "table":
        for row in slide.bullets:
            if row.count(" | ") != 1:
                raise RenderError(f"slide {slide.title!r}: table row needs one ' | ': {row!r}")
    if slide.layout == "diagram" and slide.diagram not in DIAGRAMS:
        raise RenderError(f"slide {slide.title!r}: unknown diagram {slide.diagram!r}")
    for code in _code_for(slide):
        lines = code.split("\n")
        if len(lines) > MAX_CODE_LINES:
            raise RenderError(f"slide {slide.title!r}: code has {len(lines)} lines (max {MAX_CODE_LINES})")
        for line in lines:
            if len(line) > MAX_CODE_CHARS:
                raise RenderError(
                    f"slide {slide.title!r}: line longer than {MAX_CODE_CHARS} chars: {line!r}"
                )


# ---------- drawing helpers ----------

def _font(run, size, color=None, bold=False, mono=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = THEME["mono"] if mono else THEME["font"]
    run.font.color.rgb = color or THEME["text"]


def _t(text: str) -> str:
    if _LABELS is None:
        return text
    if text in _LABELS:
        return _LABELS[text]
    if text not in NEUTRAL:
        MISSING_LABELS.add(text)
    return text


def text_box(slide, left, top, width, height, text, size=20, color=None, bold=False,
             mono=False, align=None, name=None):
    text = _t(text)
    box = slide.shapes.add_textbox(left, top, width, height)
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if align is not None:
            p.alignment = align
        run = p.add_run()
        run.text = line
        _font(run, size, color, bold, mono)
    return box


def _code_box(slide, left, top, width, height, code, name="code", size=CODE_PT):
    bg = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    bg.adjustments[0] = 0.03
    bg.fill.solid()
    bg.fill.fore_color.rgb = THEME["code_bg"]
    bg.line.fill.background()
    bg.shadow.inherit = False
    bg.name = name + "-bg"
    box = slide.shapes.add_textbox(left + Inches(0.25), top + Inches(0.15),
                                   width - Inches(0.5), height - Inches(0.3))
    box.name = name
    tf = box.text_frame
    tf.word_wrap = False
    for i, tokens in enumerate(tokenize(code)):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.0
        for kind, text in tokens or [("text", "")]:
            run = p.add_run()
            run.text = text
            _font(run, size, THEME.get(kind, THEME["text"]), mono=True)
    return box


def _code_height(code: str, size: int = CODE_PT) -> Emu:
    return Inches(0.3) + Pt(size * 1.25) * len(code.split("\n"))


def _set_title(slide, title, kind=None, prs=None):
    slots = OPTIMA_SLOTS.get(slide.slide_layout.name)
    if slots:  # the template's own cover / chapter placeholders keep the template's style
        for ph in slide.placeholders:
            if ph.placeholder_format.idx == slots[0]:
                ph.text = title
                if kind == "title":  # the cover's default size is for short titles
                    for r in (r for p in ph.text_frame.paragraphs for r in p.runs):
                        r.font.size = Pt(40)
        return
    if slide.shapes.title is None and prs is not None:  # a background-only layout: draw our title
        text_box(slide, Inches(0.6), Inches(0.35), prs.slide_width - Inches(1.2), Inches(0.9), title,
                 size=TITLE_PT, bold=True, color=THEME["accent"], name="title")
        return
    if slide.shapes.title is not None:
        slide.shapes.title.text = title
        for p in slide.shapes.title.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(44 if slide.slide_layout.name in (LAYOUTS["title"], LAYOUTS["section"]) else TITLE_PT)
                r.font.name = THEME["font"]
                r.font.color.rgb = THEME["accent"] if slide.slide_layout.name != LAYOUTS["title"] else THEME["text"]
                r.font.bold = True
        if slide.slide_layout.name not in (LAYOUTS["title"], LAYOUTS["section"]):
            for p in slide.shapes.title.text_frame.paragraphs:
                p.alignment = PP_ALIGN.LEFT


def _bullet_marker(p, level):
    """A bullet like the default template's, for text boxes (no body placeholder to inherit from)."""
    from pptx.oxml.ns import qn

    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(Inches(0.35 + 0.45 * level)))
    pPr.set("indent", str(-Inches(0.3 if level == 0 else 0.22)))
    bu = pPr.makeelement(qn("a:buChar"), {"char": "•" if level == 0 else "–"})
    pPr.append(bu)


def _bullets(slide, bullets, prs):
    body = next((ph for ph in slide.placeholders if ph.placeholder_format.idx == 1), None)
    boxed = body is None
    if boxed:
        body = text_box(slide, Inches(0.8), Inches(1.6), prs.slide_width - Inches(1.6), Inches(5), "")
    tf = body.text_frame
    tf.clear()
    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.level = min((len(b) - len(b.lstrip(" "))) // 2, 4)
        run = p.add_run()
        run.text = b.strip()
        _font(run, 26 if p.level == 0 else 22, THEME["text"] if p.level == 0 else THEME["muted"])
        if boxed:
            _bullet_marker(p, p.level)


def _answer_text(value) -> str:
    if value == "undefined":
        return "undefined"
    return json.dumps(value)


# ---------- per-layout renderers ----------

def _widescreen(s, prs, kind):
    """The default template's placeholders are laid out for 4:3; stretch them to 16:9."""
    W, H = prs.slide_width, prs.slide_height
    for ph in s.placeholders:
        idx = ph.placeholder_format.idx
        if kind in ("title", "section"):
            if idx == 0:
                ph.left, ph.top, ph.width, ph.height = Inches(0.8), Inches(2.2), W - Inches(1.6), Inches(1.6)
            else:
                ph.left, ph.top, ph.width, ph.height = Inches(0.8), Inches(4.0), W - Inches(1.6), Inches(1.2)
        elif idx == 0:
            ph.left, ph.top, ph.width, ph.height = Inches(0.6), Inches(0.35), W - Inches(1.2), Inches(1.0)
        elif idx == 1:
            ph.left, ph.top, ph.width, ph.height = Inches(0.8), Inches(1.6), W - Inches(1.6), H - Inches(2.2)


def _render_slide(prs, slide_def: Slide, widescreen: bool = False, lang: str = "en",
                  demos: dict | None = None, layouts: dict | None = None):
    layout = _layout(prs, slide_def.layout, layouts)
    s = prs.slides.add_slide(layout)
    if widescreen:
        _widescreen(s, prs, slide_def.layout)
    _set_title(s, slide_def.title, slide_def.layout, prs)
    W = prs.slide_width
    left, top, width = Inches(0.6), Inches(1.5), W - Inches(1.2)

    kind = slide_def.layout
    slots = OPTIMA_SLOTS.get(s.slide_layout.name)
    if kind in ("title", "section"):
        sub_idx = slots[1] if slots else 1
        sub = next((ph for ph in s.placeholders if ph.placeholder_format.idx == sub_idx), None)
        if sub is not None:
            sub.text = "\n".join(slide_def.bullets)
            for p in ([] if slots else sub.text_frame.paragraphs):
                for r in p.runs:
                    _font(r, 24, THEME["muted"])
    elif kind == "bullets":
        _bullets(s, slide_def.bullets, prs)
    elif kind == "code":
        code = load_code(slide_def.code[0].ref)
        y = top
        if slide_def.bullets:
            text_box(s, left, y, width, Inches(0.6), "\n".join(slide_def.bullets), size=22, color=THEME["muted"])
            y += Inches(0.4) + Pt(30) * len(slide_def.bullets)
        _code_box(s, left, y, width, _code_height(code), code)
    elif kind == "two_code":
        code_w = width - Inches(4.0)
        y = top - Inches(0.1)
        for i, c in enumerate(slide_def.code[:2]):
            text_box(s, left, y, code_w, Inches(0.4), c.caption, size=18, bold=True, color=THEME["muted"])
            code = load_code(c.ref)
            h = _code_height(code, TWO_CODE_PT)
            _code_box(s, left, y + Inches(0.45), code_w, h, code, name=f"code{'' if i == 0 else '2'}",
                      size=TWO_CODE_PT)
            y += Inches(0.45) + h + Inches(0.2)
        if slide_def.bullets:
            x = left + code_w + Inches(0.4)
            text_box(s, x, top, width - code_w - Inches(0.4), Inches(4.5),
                     "\n\n".join(slide_def.bullets), size=20, color=THEME["text"])
    elif kind == "diagram":
        draw_diagram(s, slide_def.diagram, prs, lang)
        if slide_def.bullets:
            text_box(s, left, prs.slide_height - Inches(1.3),
                     min(width, Inches(10.3)) if _LOGO_CORNER else width, Inches(0.8),
                     "\n".join(slide_def.bullets), size=22, color=THEME["muted"])
    elif kind == "table":
        _table(s, slide_def.bullets)
    elif kind == "quiz":
        q = slide_def.quiz
        code = load_code(q.code.ref)
        lines = q.question.split("\n")
        too_long = [line for line in lines if len(line) > QUESTION_MAX]
        if too_long:
            raise RenderError(f"slide {slide_def.title!r}: question line over {QUESTION_MAX} chars "
                              f"(it would wrap under the code): {too_long[0]!r}")
        text_box(s, left, top - Inches(0.1), width, Inches(0.45) * len(lines), q.question, size=24, bold=True,
                 name="question")
        y = top + Inches(0.6) + Inches(0.45) * (len(lines) - 1)
        h = _code_height(code)
        _code_box(s, left, y, width, h, code)
        if q.input is not None:
            text_box(s, left, y + h + Inches(0.15), width, Inches(0.5),
                     "input = " + json.dumps(q.input), size=CODE_PT, mono=True, name="input",
                     color=THEME["muted"])
    else:
        raise RenderError(f"slide {slide_def.title!r}: unknown layout {kind!r}")

    if slide_def.tier == "extension":
        text_box(s, W - Inches(1.6), Inches(0.2), Inches(1.3), Inches(0.4), "Extra", size=14, bold=True,
                 color=THEME["muted"], align=PP_ALIGN.RIGHT, name="extra")
    _notes(s, slide_def, lang, demos)
    return s


def _table(s, rows):
    """First row: column headers. Other rows: 'code | meaning'."""
    step = min(0.72, (4.2 if _LOGO_CORNER else 4.9) / max(len(rows) - 1, 1))
    for i, row in enumerate(rows):
        code, meaning = row.split(" | ")
        y = Inches(1.45 + (0 if i == 0 else 0.15 + i * step))
        if i == 0:
            text_box(s, Inches(0.8), y, Inches(5.6), Inches(0.5), code, size=20, bold=True, color=THEME["muted"])
            text_box(s, Inches(6.7), y, Inches(6.0), Inches(0.5), meaning, size=20, bold=True,
                     color=THEME["muted"])
            continue
        if i % 2:
            band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), y - Inches(0.08), Inches(12.1),
                                      Inches(step))
            band.fill.solid()
            band.fill.fore_color.rgb = THEME["code_bg"]
            band.line.fill.background()
            band.shadow.inherit = False
        text_box(s, Inches(0.8), y, Inches(5.8), Inches(0.5), code, size=20, mono=True,
                 color=THEME["keyword"], name="table-code")
        text_box(s, Inches(6.7), y, Inches(6.0), Inches(0.5), meaning, size=21, name="table-meaning")


def _quiz_answer(slide_def: Slide, lang: str = "en") -> str:
    q = slide_def.quiz
    value = opa_eval(q.query, q.files, q.input)
    if q.expect is not None and value != q.expect:
        raise RenderError(f"slide {slide_def.title!r}: OPA answered {_answer_text(value)}, "
                          f"content expects {_answer_text(q.expect)}")
    return NOTES[lang]["quiz"].format(answer=_answer_text(value))


def _notes(s, slide_def: Slide, lang: str = "en", demos: dict | None = None):
    words = NOTES[lang]
    parts = [_quiz_answer(slide_def, lang)] if slide_def.quiz else []
    parts += [slide_def.notes] if slide_def.notes else []
    if slide_def.demo is not None:
        d = load_demo(slide_def.demo)
        title, say, expect = (demos or {}).get(d.number, (d.title, d.say, d.expect))
        parts.append(f"{words['demo']} {d.number}: {title}")
        parts.extend(d.commands)
        parts.append(f"{words['say']}: {say}")
        if expect:
            parts.append(f"{words['expect']}: {expect}")
    if parts:
        s.notes_slide.notes_text_frame.text = "\n\n".join(parts)


def _arrow(slide, x1, y1, x2, y2, label="", label_dy=-0.45, label_dx=0.0):
    from pptx.enum.shapes import MSO_CONNECTOR
    from pptx.oxml.ns import qn

    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    line.line.color.rgb = THEME["muted"]
    line.line.width = Pt(2)
    ln = line.line._get_or_add_ln()
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    if label:
        lx, ly = min(x1, x2) + label_dx, (y1 + y2) / 2 + label_dy
        w = max(abs(x2 - x1), 2.4)
        text_box(slide, Inches(lx - (w - abs(x2 - x1)) / 2), Inches(ly), Inches(w), Inches(0.4), label,
                 size=16, color=THEME["muted"], align=PP_ALIGN.CENTER)


LIGHT = RGBColor(0xE8, 0xF0, 0xFA)
ICONS = Path(__file__).resolve().parent / "icons"  # credits: icons/LICENSE.md


def _icon(slide, name, x, y, size=0.9):
    path = ICONS / f"{name}.png"
    if not path.is_file():
        raise RenderError(f"unknown icon {name!r}: no file {path}")
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(size), Inches(size))


def _node(s, cx, y, icon, title, sub="", size=0.9, w=2.8):
    """An icon centered on cx, with a bold title and a muted subtitle under it."""
    _icon(s, icon, cx - size / 2, y, size)
    text_box(s, Inches(cx - w / 2), Inches(y + size + 0.05), Inches(w), Inches(0.45), title, size=20,
             bold=True, color=THEME["text"], align=PP_ALIGN.CENTER)
    if sub:
        text_box(s, Inches(cx - w / 2), Inches(y + size + 0.5), Inches(w), Inches(0.8), sub, size=16,
                 color=THEME["muted"], align=PP_ALIGN.CENTER)


def _header(s, x, y, w, text):
    text_box(s, Inches(x), Inches(y), Inches(w), Inches(0.5), text, size=22, bold=True,
             color=THEME["accent"], align=PP_ALIGN.CENTER)


def _pep_pdp(s):
    _node(s, 1.6, 3.0, "user", "Request", "user, app, agent")
    _node(s, 4.8, 3.0, "server", "Service (PEP)", "enforces")
    _node(s, 10.8, 3.0, "opa", "OPA (PDP)", "decides")
    _node(s, 9.4, 1.3, "policy", "Policy (Rego)", size=0.7, w=2.4)
    _node(s, 12.2, 1.3, "database", "Data (JSON)", size=0.7, w=2.0)
    _arrow(s, 2.1, 3.45, 4.3, 3.45)
    _arrow(s, 5.3, 3.25, 10.3, 3.25, "Query (JSON input)")
    _arrow(s, 10.3, 3.7, 5.3, 3.7, "Decision (JSON)", label_dy=0.1)
    _arrow(s, 9.6, 2.55, 10.4, 3.0)
    _arrow(s, 12.0, 2.55, 11.2, 3.0)


def _idp_opa(s):
    _node(s, 1.5, 2.6, "user", "User")
    _node(s, 5.0, 2.6, "id-card", "Okta / NetIQ", "identity provider")
    _node(s, 8.6, 2.6, "server", "App / API", "(PEP)")
    _node(s, 11.9, 2.6, "opa", "OPA", "(PDP)")
    _arrow(s, 2.0, 3.05, 4.5, 3.05, "sign in")
    _arrow(s, 5.5, 3.05, 8.1, 3.05, "token")
    _arrow(s, 9.1, 3.05, 11.4, 3.05, "allowed?")
    _header(s, 2.6, 1.5, 4.8, "Authentication: who you are")
    _header(s, 8.1, 1.5, 5.1, "Authorization: what you may do")


def _agent_delegation(s):
    _node(s, 1.4, 1.6, "user", "Dave", "the user")
    _node(s, 4.6, 1.6, "agent", "AI agent", "support-copilot")
    _node(s, 8.0, 1.6, "gateway", "Gateway (PEP)", "or MCP server")
    _node(s, 11.6, 1.6, "globe", "Tool / API", "crm.get_customer")
    _arrow(s, 1.9, 2.05, 4.1, 2.05, "asks")
    _arrow(s, 5.1, 2.05, 7.5, 2.05, "tool call + token\n+ agent ID", label_dy=-0.75)
    _arrow(s, 8.5, 2.05, 11.1, 2.05, "if allowed")
    _node(s, 8.0, 4.1, "opa", "OPA (PDP)", "allowed = agent ∩ user,\nplus approval for high-risk tools", size=0.7, w=4.2)
    _arrow(s, 7.75, 3.5, 7.75, 4.05, "check", label_dy=-0.2, label_dx=-1.3)
    _arrow(s, 8.25, 4.05, 8.25, 3.5, "decision", label_dy=-0.2, label_dx=1.3)


def _three_pains(s):
    pains = (
        ("server", "Copied in every app", "each app reads groups\nand roles its own way"),
        ("logs", "Nobody can audit it", "'who can approve payments?'\nmeans reading code"),
        ("warning", "Change needs a release", "a rule change means\nredeploying every app"),
    )
    for i, (icon, title, sub) in enumerate(pains):
        _node(s, 2.4 + i * 4.27, 2.0, icon, title, sub, size=1.1, w=3.9)


def _xacml_roles(s):
    rows = (
        ("server", "PEP", "enforcement point", "App or gateway: asks, then obeys"),
        ("opa", "PDP", "decision point", "OPA: evaluates the Rego policy"),
        ("policy", "PAP", "administration point", "Git, pull requests and CI"),
        ("id-card", "PIP", "information point", "JWT claims and data bundles"),
    )
    _header(s, 1.7, 1.35, 4.6, "Role")
    _header(s, 7.9, 1.35, 5.0, "In the OPA world")
    for i, (icon, abbr, name, ours) in enumerate(rows):
        y = 1.95 + i * 0.98
        _icon(s, icon, 0.9, y, 0.65)
        text_box(s, Inches(1.8), Inches(y + 0.08), Inches(1.2), Inches(0.5), abbr, size=24, bold=True,
                 color=THEME["accent"])
        text_box(s, Inches(3.0), Inches(y + 0.12), Inches(3.6), Inches(0.5), name, size=20,
                 color=THEME["muted"])
        _arrow(s, 6.6, y + 0.33, 7.6, y + 0.33)
        text_box(s, Inches(7.9), Inches(y + 0.1), Inches(5.2), Inches(0.5), ours, size=22, bold=True)


def _deployments(s):
    cols = ((2.4, "Sidecar", "Local HTTP", "the app calls OPA\non the same host"),
            (6.67, "Central service", "Network HTTP", "several apps share\none OPA service"),
            (10.9, "Go library", "In process", "the app evaluates\npolicy itself (Go SDK)"))
    for cx, title, how, sub in cols:
        _header(s, cx - 1.9, 1.5, 3.8, title)
        text_box(s, Inches(cx - 1.9), Inches(3.75), Inches(3.8), Inches(0.5), how, size=22, bold=True,
                 color=THEME["accent"], align=PP_ALIGN.CENTER)
        text_box(s, Inches(cx - 1.9), Inches(4.3), Inches(3.8), Inches(0.8), sub, size=18,
                 color=THEME["muted"], align=PP_ALIGN.CENTER)
    _icon(s, "server", 1.2, 2.45, 0.8)
    _arrow(s, 2.1, 2.85, 2.8, 2.85)
    _icon(s, "opa", 2.9, 2.45, 0.8)
    _icon(s, "laptop", 4.9, 2.2, 0.6)
    _icon(s, "server", 4.9, 2.95, 0.6)
    _arrow(s, 5.6, 2.5, 6.25, 2.8)
    _arrow(s, 5.6, 3.25, 6.25, 2.95)
    _icon(s, "globe", 6.3, 2.5, 0.7)
    _arrow(s, 7.1, 2.85, 7.6, 2.85)
    _icon(s, "opa", 7.7, 2.45, 0.8)
    _icon(s, "opa", 10.5, 2.45, 0.8)


def _bundles_logs(s):
    _node(s, 1.9, 1.7, "database", "Bundle service", "Git, CI, S3, OCP", w=3.2)
    _node(s, 6.67, 1.7, "opa", "OPA", "one or many instances")
    _node(s, 11.4, 1.7, "server", "Application", "(PEP)")
    _arrow(s, 6.1, 1.95, 2.5, 1.95, "request bundle")
    _arrow(s, 2.5, 2.45, 6.1, 2.45, "Policy and data", label_dy=0.05)
    _arrow(s, 10.8, 1.95, 7.25, 1.95, "query")
    _arrow(s, 7.25, 2.45, 10.8, 2.45, "decision", label_dy=0.05)
    _arrow(s, 6.67, 3.5, 6.67, 4.3)
    _icon(s, "logs", 6.32, 4.4, 0.7)
    text_box(s, Inches(7.2), Inches(4.5), Inches(5.5), Inches(0.5), "Decision logs and status", size=22,
             bold=True)
    text_box(s, Inches(7.2), Inches(4.95), Inches(5.5), Inches(0.5), "to the SIEM and monitoring", size=18,
             color=THEME["muted"])


def _use_cases(s):
    cases = (
        ("server", "Gatekeeper", "Kubernetes: checks each resource\nbefore the cluster accepts it"),
        ("gateway", "Envoy", "Service mesh: the proxy asks OPA\non every request"),
        ("policy", "Conftest", "CI: checks Terraform plans and\nconfig files before deploy"),
    )
    for i, (icon, title, sub) in enumerate(cases):
        _node(s, 2.4 + i * 4.27, 2.0, icon, title, sub, size=1.1, w=4.1)


def _idp_decoupled(s):
    _header(s, 0.5, 1.5, 3.4, "Before SSO")
    _node(s, 2.2, 2.3, "server", "App", "checks passwords\nand decides access")
    _header(s, 4.4, 1.5, 4.6, "Today")
    _node(s, 5.1, 2.3, "id-card", "Okta / OpenText", "checks who you are", w=2.4)
    _node(s, 7.5, 2.3, "server", "App", "trusts a signed token,\nstill decides access", w=2.4)
    _arrow(s, 5.6, 2.75, 7.0, 2.75, "token")
    _header(s, 9.4, 1.5, 3.6, "With OPA")
    _node(s, 9.8, 2.3, "id-card", "IdP", "who you are", size=0.8, w=1.5)
    _node(s, 11.2, 2.3, "server", "App", "enforces", size=0.8, w=1.5)
    _node(s, 12.5, 2.3, "opa", "OPA", "decides", size=0.8, w=1.5)
    _arrow(s, 10.25, 2.7, 10.75, 2.7)
    _arrow(s, 11.65, 2.7, 12.05, 2.7)


def _panel(s, x, w, title, names, fill):
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(3.0), Inches(w), Inches(2.95))
    box.adjustments[0] = 0.06
    box.fill.solid()
    box.fill.fore_color.rgb = fill
    box.line.fill.background()
    box.shadow.inherit = False
    text_box(s, Inches(x), Inches(3.1), Inches(w), Inches(0.5), title, size=22, bold=True,
             color=THEME["accent"], align=PP_ALIGN.CENTER)
    for i, (name, note, strong) in enumerate(names):
        cx = x + w / 4 + (i % 2) * w / 2
        y = 3.8 + (i // 2) * 1.0
        text_box(s, Inches(cx - w / 4), Inches(y), Inches(w / 2), Inches(0.45), name, size=22 if strong else 20,
                 bold=strong, color=THEME["text"] if strong else THEME["muted"], align=PP_ALIGN.CENTER)
        text_box(s, Inches(cx - w / 4), Inches(y + 0.4), Inches(w / 2), Inches(0.4), note, size=15,
                 color=THEME["muted"], align=PP_ALIGN.CENTER)


def _authz_landscape(s):
    text_box(s, Inches(0.6), Inches(1.4), Inches(12.1), Inches(0.4), "Standards", size=16, bold=True,
             color=THEME["muted"], align=PP_ALIGN.CENTER)
    for cx, name, sub in ((2.6, "XACML", "OASIS, 2003 · XML"), (6.67, "ALFA", "2014 · readable XACML"),
                          (10.7, "AuthZEN", "OpenID, final 2026 · the API")):
        text_box(s, Inches(cx - 1.8), Inches(1.8), Inches(3.6), Inches(0.5), name, size=24, bold=True,
                 color=THEME["text"], align=PP_ALIGN.CENTER)
        text_box(s, Inches(cx - 1.8), Inches(2.25), Inches(3.6), Inches(0.4), sub, size=15,
                 color=THEME["muted"], align=PP_ALIGN.CENTER)
    _arrow(s, 3.9, 2.05, 5.4, 2.05)
    _arrow(s, 7.95, 2.05, 9.4, 2.05)
    _panel(s, 0.6, 5.9, "Policy as code (ABAC)", (
        ("Open Policy Agent", "today's talk", True), ("Cerbos", "", True),
        ("Cedar", "AWS", False), ("Casbin", "", False)), RGBColor(0xEE, 0xF1, 0xF4))
    _panel(s, 6.8, 5.9, "Policy as data (ReBAC)", (
        ("OpenFGA", "Okta · Zanzibar-style", True), ("SpiceDB", "Zanzibar-style", False),
        ("Ory Keto", "Zanzibar-style", False), ("Oso", "", False)), LIGHT)
    _icon(s, "opa", 0.85, 3.08, 0.55)
    _icon(s, "database", 7.05, 3.12, 0.5)


def _fail_closed(s):
    rows = (
        ("allow", '{"result": true}', "Allow: 200, send the data", THEME["true"]),
        ("deny", '{"result": false}', "Deny: 403, OPA said no", THEME["false"]),
        ("deny", "{}  (undefined)", "Deny: 503, no decision", THEME["false"]),
        ("warning", "OPA unreachable or error", "Deny: 503, no decision", THEME["false"]),
    )
    for i, (icon, response, outcome, color) in enumerate(rows):
        y = 1.6 + i * 1.05
        _icon(s, icon, 0.9, y, 0.7)
        text_box(s, Inches(1.9), Inches(y + 0.1), Inches(5.2), Inches(0.5), response, size=22, mono=True)
        _arrow(s, 7.2, y + 0.35, 8.2, y + 0.35)
        text_box(s, Inches(8.5), Inches(y + 0.1), Inches(4.5), Inches(0.5), outcome, size=22, bold=True,
                 color=color)


def _trust_inputs(s):
    _node(s, 1.6, 1.7, "id-card", "Identity provider", "Okta / OpenText", w=3.0)
    _node(s, 5.3, 1.7, "server", "App (PEP)", "passes the raw token,\ntrusts nothing else", w=3.0)
    _node(s, 9.4, 1.7, "opa", "OPA (PDP)", "1. checks the token\n2. groups → permissions", w=3.4)
    _node(s, 12.3, 1.85, "database", "data.org", "roles → permissions", size=0.7, w=2.0)
    _arrow(s, 2.1, 2.15, 4.8, 2.15, "signed token")
    _arrow(s, 5.8, 2.15, 8.9, 2.15, "token + action")
    _arrow(s, 11.9, 2.2, 9.9, 2.2)
    text_box(s, Inches(4.0), Inches(4.3), Inches(8.6), Inches(0.5),
             "Lab 04 · or check it in the gateway and send only verified claims", size=18,
             color=THEME["muted"], align=PP_ALIGN.CENTER)


def _ownership(s):
    owners = (
        ("policy", "Policy owner", "Security / IAM:\nwrite and review the rules"),
        ("server", "App / gateway team", "build the input, enforce,\nfail closed"),
        ("id-card", "Data owners", "Okta, OpenText, IGA:\nkeep facts true and fresh"),
        ("logs", "Operations", "run OPA, watch health,\nship decision logs"),
    )
    for i, (icon, title, sub) in enumerate(owners):
        _node(s, 1.9 + i * 3.2, 2.2, icon, title, sub, size=1.0, w=3.1)


DIAGRAMS = {"pep_pdp": _pep_pdp, "idp_opa": _idp_opa, "agent_delegation": _agent_delegation,
            "idp_decoupled": _idp_decoupled, "three_pains": _three_pains, "xacml_roles": _xacml_roles,
            "deployments": _deployments, "authz_landscape": _authz_landscape, "bundles_logs": _bundles_logs, "use_cases": _use_cases,
            "fail_closed": _fail_closed, "trust_inputs": _trust_inputs, "ownership": _ownership}


def draw_diagram(slide, name, prs=None, lang="en"):
    global _LABELS
    if name not in DIAGRAMS:
        raise RenderError(f"unknown diagram {name!r}; known: {', '.join(DIAGRAMS)}")
    _LABELS = LABELS_ES if lang == "es" else None
    try:
        DIAGRAMS[name](slide)
    finally:
        _LABELS = None


def _layout(prs, kind, layouts=None):
    wanted = (layouts or LAYOUTS)[kind]
    for layout in prs.slide_layouts:
        if layout.name == wanted:
            return layout
    names = ", ".join(l.name for l in prs.slide_layouts)
    raise RenderError(f"template has no layout named {wanted!r}; available: {names}")


def _drop_unused_layouts(prs, used: set[str]) -> None:
    """Keep only the template layouts the deck uses, so its sample media is not shipped."""
    for layout in list(prs.slide_layouts):
        if layout.name not in used:
            prs.slide_layouts.remove(layout)


def _drop_empty_placeholders(slide) -> None:
    for ph in list(slide.placeholders):
        if not (ph.has_text_frame and ph.text_frame.text.strip()):
            ph._element.getparent().remove(ph._element)


def render(slides: Sequence[Slide], out: Path, length: int = 60, template: Path | None = None,
           lang: str = "en", demos: dict | None = None) -> None:
    """Build the deck. Extension slides are hidden when ``length`` is 60.

    With the Optima LatAm template, slides go on its minimal layouts (OPTIMA_LAYOUTS);
    with another template, on the layouts named in LAYOUTS.
    """
    global _LOGO_CORNER
    MISSING_LABELS.clear()
    for sd in slides:
        try:
            _validate(sd)
        except SnippetError as e:
            raise RenderError(f"slide {sd.title!r}: {e}") from e

    layouts = LAYOUTS
    if template:
        prs = Presentation(str(template))
        sld_ids = prs.slides._sldIdLst
        for sld_id in list(sld_ids):  # start from the template's layouts only
            prs.part.drop_rel(sld_id.rId)
            sld_ids.remove(sld_id)
        names = {l.name for l in prs.slide_layouts}
        if set(OPTIMA_LAYOUTS.values()) <= names:
            layouts = OPTIMA_LAYOUTS
            _drop_unused_layouts(prs, {layouts[sd.layout] for sd in slides})
    else:
        prs = Presentation()
        prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    for kind in {sd.layout for sd in slides}:
        _layout(prs, kind, layouts)
    _LOGO_CORNER = layouts is OPTIMA_LAYOUTS

    for sd in slides:
        try:
            s = _render_slide(prs, sd, widescreen=template is None, lang=lang, demos=demos, layouts=layouts)
        except SnippetError as e:
            raise RenderError(f"slide {sd.title!r}: {e}") from e
        if layouts is OPTIMA_LAYOUTS:
            _drop_empty_placeholders(s)
        if sd.tier == "extension" and length == 60:
            s._element.set("show", "0")

    _LOGO_CORNER = False
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
