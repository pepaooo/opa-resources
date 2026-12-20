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
from .model import Slide
from .snippets import SnippetError, load_code, opa_eval

MAX_CODE_LINES = 15
MAX_CODE_CHARS = 64
CODE_PT = 20  # single-column code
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
    "quiz_q": "Title Only",
    "quiz_a": "Title Only",
}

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


def text_box(slide, left, top, width, height, text, size=20, color=None, bold=False,
             mono=False, align=None, name=None):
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


def _set_title(slide, title):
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


def _bullets(slide, bullets, prs):
    body = next((ph for ph in slide.placeholders if ph.placeholder_format.idx == 1), None)
    if body is None:
        body = text_box(slide, Inches(0.8), Inches(1.6), prs.slide_width - Inches(1.6), Inches(5), "")
    tf = body.text_frame
    tf.clear()
    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.level = min((len(b) - len(b.lstrip(" "))) // 2, 4)
        run = p.add_run()
        run.text = b.strip()
        _font(run, 26 if p.level == 0 else 22, THEME["text"] if p.level == 0 else THEME["muted"])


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


def _render_slide(prs, slide_def: Slide, widescreen: bool = False):
    layout = _layout(prs, slide_def.layout)
    s = prs.slides.add_slide(layout)
    if widescreen:
        _widescreen(s, prs, slide_def.layout)
    _set_title(s, slide_def.title)
    W = prs.slide_width
    left, top, width = Inches(0.6), Inches(1.5), W - Inches(1.2)

    kind = slide_def.layout
    if kind in ("title", "section"):
        sub = next((ph for ph in s.placeholders if ph.placeholder_format.idx == 1), None)
        if sub is not None:
            sub.text = "\n".join(slide_def.bullets)
            for p in sub.text_frame.paragraphs:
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
        draw_diagram(s, slide_def.diagram, prs)
        if slide_def.bullets:
            text_box(s, left, prs.slide_height - Inches(1.3), width, Inches(0.8),
                     "\n".join(slide_def.bullets), size=22, color=THEME["muted"])
    elif kind in ("quiz_q", "quiz_a"):
        q = slide_def.quiz
        code = load_code(q.code.ref)
        text_box(s, left, top - Inches(0.1), width, Inches(0.5), q.question, size=24, bold=True)
        y = top + Inches(0.6)
        h = _code_height(code)
        _code_box(s, left, y, width, h, code)
        if q.input is not None:
            text_box(s, left, y + h + Inches(0.15), width, Inches(0.5),
                     "input = " + json.dumps(q.input), size=CODE_PT, mono=True, name="input",
                     color=THEME["muted"])
        if kind == "quiz_a":
            value = opa_eval(q.query, q.files, q.input)
            if q.expect is not None and value != q.expect:
                raise RenderError(f"slide {slide_def.title!r}: OPA answered {_answer_text(value)}, "
                                  f"content expects {_answer_text(q.expect)}")
            color = THEME["true"] if value is True else THEME["false"] if value in (False, "undefined") else THEME["accent"]
            text_box(s, left, prs.slide_height - Inches(1.1), width, Inches(0.8),
                     f"OPA says:  {_answer_text(value)}", size=32, bold=True, color=color, name="answer",
                     align=PP_ALIGN.RIGHT)
    else:
        raise RenderError(f"slide {slide_def.title!r}: unknown layout {kind!r}")

    if slide_def.tier == "extension":
        text_box(s, W - Inches(1.6), Inches(0.2), Inches(1.3), Inches(0.4), "Extra", size=14, bold=True,
                 color=THEME["muted"], align=PP_ALIGN.RIGHT, name="extra")
    _notes(s, slide_def)
    return s


def _notes(s, slide_def: Slide):
    parts = [slide_def.notes] if slide_def.notes else []
    if slide_def.demo is not None:
        d = load_demo(slide_def.demo)
        parts.append(f"Demo {d.number}: {d.title}")
        parts.extend(d.commands)
        parts.append(f"Say: {d.say}")
        if d.expect:
            parts.append(f"Expect: {d.expect}")
    if parts:
        s.notes_slide.notes_text_frame.text = "\n\n".join(parts)


def _box(slide, x, y, w, h, text, fill=None, size=20):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill or THEME["code_bg"]
    shape.line.color.rgb = THEME["accent"]
    shape.line.width = Pt(1.5)
    shape.shadow.inherit = False
    tf = shape.text_frame
    tf.word_wrap = True
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = line
        _font(run, size if i == 0 else size - 4, THEME["text"], bold=(i == 0))
    return shape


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


def _pep_pdp(s):
    _box(s, 0.6, 3.3, 2.2, 1.2, "Request\nuser, app, agent")
    _box(s, 4.0, 3.3, 2.8, 1.2, "Service (PEP)\nenforces")
    _box(s, 9.4, 3.3, 2.8, 1.2, "OPA (PDP)\ndecides", fill=LIGHT)
    _box(s, 8.4, 1.5, 2.2, 1.0, "Policy (Rego)")
    _box(s, 11.0, 1.5, 2.0, 1.0, "Data (JSON)")
    _arrow(s, 2.8, 3.9, 4.0, 3.9)
    _arrow(s, 6.8, 3.6, 9.4, 3.6, "Query (JSON input)")
    _arrow(s, 9.4, 4.2, 6.8, 4.2, "Decision (JSON)", label_dy=0.1)
    _arrow(s, 9.5, 2.5, 10.2, 3.3)
    _arrow(s, 12.0, 2.5, 11.4, 3.3)


def _idp_opa(s):
    _box(s, 0.5, 2.8, 2.0, 1.2, "User")
    _box(s, 3.6, 2.8, 2.8, 1.2, "Okta / NetIQ\nidentity provider")
    _box(s, 7.4, 2.8, 2.4, 1.2, "App / API\n(PEP)")
    _box(s, 10.8, 2.8, 2.2, 1.2, "OPA\n(PDP)", fill=LIGHT)
    _arrow(s, 2.5, 3.4, 3.6, 3.4, "sign in")
    _arrow(s, 6.4, 3.4, 7.4, 3.4, "token")
    _arrow(s, 9.8, 3.4, 10.8, 3.4, "allowed?")
    text_box(s, Inches(3.3), Inches(4.2), Inches(3.4), Inches(0.9), "Authentication\nwho you are",
             size=20, color=THEME["accent"], align=PP_ALIGN.CENTER)
    text_box(s, Inches(10.2), Inches(4.2), Inches(3.4), Inches(0.9), "Authorization\nwhat you may do",
             size=20, color=THEME["accent"], align=PP_ALIGN.CENTER)


def _agent_deputy(s):
    _box(s, 0.6, 2.2, 2.2, 1.2, "User\ndave")
    _box(s, 4.4, 2.2, 2.8, 1.2, "AI agent\nsupport-copilot")
    _box(s, 9.8, 2.2, 2.8, 1.2, "Tool / API\ncrm.get_customer")
    _box(s, 4.0, 4.6, 3.6, 1.3, "OPA\nallowed = agent ∩ user", fill=LIGHT)
    _arrow(s, 2.8, 2.8, 4.4, 2.8, "asks")
    _arrow(s, 7.2, 2.8, 9.8, 2.8, "calls on dave's behalf")
    _arrow(s, 5.8, 3.4, 5.8, 4.6, "may I?", label_dy=-0.2, label_dx=1.0)


DIAGRAMS = {"pep_pdp": _pep_pdp, "idp_opa": _idp_opa, "agent_deputy": _agent_deputy}


def draw_diagram(slide, name, prs=None):
    if name not in DIAGRAMS:
        raise RenderError(f"unknown diagram {name!r}; known: {', '.join(DIAGRAMS)}")
    DIAGRAMS[name](slide)


def _layout(prs, kind):
    wanted = LAYOUTS[kind]
    for layout in prs.slide_layouts:
        if layout.name == wanted:
            return layout
    names = ", ".join(l.name for l in prs.slide_layouts)
    raise RenderError(f"template has no layout named {wanted!r}; available: {names}")


def render(slides: Sequence[Slide], out: Path, length: int = 60, template: Path | None = None) -> None:
    """Build the deck. Extension slides are hidden when ``length`` is 60."""
    for sd in slides:
        try:
            _validate(sd)
        except SnippetError as e:
            raise RenderError(f"slide {sd.title!r}: {e}") from e

    if template:
        prs = Presentation(str(template))
        sld_ids = prs.slides._sldIdLst
        for sld_id in list(sld_ids):  # start from the template's layouts only
            prs.part.drop_rel(sld_id.rId)
            sld_ids.remove(sld_id)
    else:
        prs = Presentation()
        prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    for kind in {sd.layout for sd in slides}:
        _layout(prs, kind)

    for sd in slides:
        try:
            s = _render_slide(prs, sd, widescreen=template is None)
        except SnippetError as e:
            raise RenderError(f"slide {sd.title!r}: {e}") from e
        if sd.tier == "extension" and length == 60:
            s._element.set("show", "0")

    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
