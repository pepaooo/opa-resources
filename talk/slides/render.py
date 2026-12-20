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
CODE_PT = 18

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


def _code_box(slide, left, top, width, height, code, name="code"):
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
            _font(run, CODE_PT, THEME.get(kind, THEME["text"]), mono=True)
    return box


def _code_height(code: str) -> Emu:
    return Inches(0.3) + Pt(CODE_PT * 1.25) * len(code.split("\n"))


def _set_title(slide, title):
    if slide.shapes.title is not None:
        slide.shapes.title.text = title
        for p in slide.shapes.title.text_frame.paragraphs:
            for r in p.runs:
                r.font.name = THEME["font"]
                r.font.color.rgb = THEME["accent"] if slide.slide_layout.name != LAYOUTS["title"] else THEME["text"]
                r.font.bold = True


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

def _render_slide(prs, slide_def: Slide):
    layout = _layout(prs, slide_def.layout)
    s = prs.slides.add_slide(layout)
    _set_title(s, slide_def.title)
    W = prs.slide_width
    left, top, width = Inches(0.6), Inches(1.5), W - Inches(1.2)

    kind = slide_def.layout
    if kind in ("title", "section"):
        sub = next((ph for ph in s.placeholders if ph.placeholder_format.idx == 1), None)
        if sub is not None:
            sub.text = "\n".join(slide_def.bullets)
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
        col = (width - Inches(0.4)) // 2
        for i, c in enumerate(slide_def.code[:2]):
            x = left + i * (col + Inches(0.4))
            text_box(s, x, top, col, Inches(0.5), c.caption, size=20, bold=True, color=THEME["muted"])
            code = load_code(c.ref)
            _code_box(s, x, top + Inches(0.6), col, _code_height(code), code, name=f"code{'' if i == 0 else '2'}")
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
        code_w = width * 0.6 if q.input is not None else width
        _code_box(s, left, y, int(code_w), _code_height(code), code)
        if q.input is not None:
            x = left + int(code_w) + Inches(0.3)
            text_box(s, x, y, width - int(code_w) - Inches(0.3), Inches(0.4), "input", size=18, bold=True,
                     color=THEME["muted"])
            text_box(s, x, y + Inches(0.4), width - int(code_w) - Inches(0.3), Inches(3),
                     json.dumps(q.input, indent=1), size=16, mono=True, name="input")
        if kind == "quiz_a":
            value = opa_eval(q.query, q.files, q.input)
            color = THEME["true"] if value is True else THEME["false"] if value in (False, "undefined") else THEME["accent"]
            text_box(s, left, prs.slide_height - Inches(1.2), width, Inches(0.8),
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


def draw_diagram(slide, name, prs=None):
    raise RenderError(f"unknown diagram {name!r}")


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
            s = _render_slide(prs, sd)
        except SnippetError as e:
            raise RenderError(f"slide {sd.title!r}: {e}") from e
        if sd.tier == "extension" and length == 60:
            s._element.set("show", "0")

    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
