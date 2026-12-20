"""Read demo commands and talking points from talk/demo-script.md."""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass
from pathlib import Path

from .snippets import REPO, SnippetError

DEMO_SCRIPT = REPO / "talk" / "demo-script.md"
_HEADING = re.compile(r"^## Demo (\d+): (.+?)\s*$")


@dataclass(frozen=True)
class Demo:
    number: int
    title: str
    commands: tuple[str, ...]
    say: str
    expect: str | None


def _field(lines: list[str], label: str) -> str | None:
    prefix = f"**{label}:**"
    for line in lines:
        if line.startswith(prefix):
            return line[len(prefix) :].strip().strip('"').strip()
    return None


def load_demo(number: int, path: Path = DEMO_SCRIPT) -> Demo:
    """Return demo ``number`` from the demo script, or raise SnippetError."""
    lines = path.read_text().splitlines()
    start = title = None
    for i, line in enumerate(lines):
        m = _HEADING.match(line)
        if m and int(m.group(1)) == number:
            start, title = i + 1, m.group(2)
            break
    if start is None:
        raise SnippetError(f"Demo {number} not found in {path}")
    end = next((j for j in range(start, len(lines)) if lines[j].startswith("## ")), len(lines))
    section = lines[start:end]

    commands: list[str] = []
    fence: list[str] | None = None  # lines of the open fence
    is_bash = False
    for line in section:
        if line.strip().startswith("```"):
            if fence is None:
                fence, is_bash = [], line.strip() == "```bash"
            else:
                if is_bash:
                    commands.append(textwrap.dedent("\n".join(fence)).strip())
                fence = None
        elif fence is not None:
            fence.append(line)

    say = _field(section, "Say")
    if not say:
        raise SnippetError(f"Demo {number} in {path} has no **Say:** line")
    return Demo(number, title, tuple(commands), say, _field(section, "Expect"))
