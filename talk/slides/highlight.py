"""A minimal Rego tokenizer, enough to color code on slides."""

from __future__ import annotations

import re

KEYWORDS = "package import default if contains some in every not else with as"
_TOKEN = re.compile(
    r'(?P<string>"(?:\\.|[^"\\])*")'
    r"|(?P<comment>#.*)"
    rf"|(?P<keyword>\b(?:{'|'.join(KEYWORDS.split())})\b)"
    r"|(?P<operator>:=|==|!=|<=|>=|<|>|&)"
)


def tokenize(code: str) -> list[list[tuple[str, str]]]:
    """Split each line into (kind, text) tokens; texts rejoin to the line."""
    out = []
    for line in code.split("\n"):
        tokens, pos = [], 0
        for m in _TOKEN.finditer(line):
            if m.start() > pos:
                tokens.append(("text", line[pos : m.start()]))
            tokens.append((m.lastgroup, m.group()))
            pos = m.end()
        if pos < len(line):
            tokens.append(("text", line[pos:]))
        out.append(tokens)
    return out
