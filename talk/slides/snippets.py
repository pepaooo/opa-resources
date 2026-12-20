"""Load code for slides from repo files, and evaluate queries with the OPA CLI."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import textwrap
from collections.abc import Sequence
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]

_REGION = re.compile(r"^\s*# region: (\S+)\s*$")
_END = re.compile(r"^\s*# endregion\s*$")
_HEADER = re.compile(r"^\s*(#|package\s|import\s|$)")


class SnippetError(Exception):
    """A snippet or OPA query could not be loaded or evaluated."""


def _clean(lines: list[str]) -> str:
    lines = [l for l in lines if not (_REGION.match(l) or _END.match(l))]
    text = textwrap.dedent("\n".join(lines).expandtabs(4))
    return text.strip("\n")


def load_code(ref: str) -> str:
    """Return the code a slide shows for ``path`` or ``path#region``."""
    path, _, region = ref.partition("#")
    file = REPO / path
    if not file.is_file():
        raise SnippetError(f"snippet file not found: {path}")
    lines = file.read_text().splitlines()

    if not region:
        start = 0
        while start < len(lines) and _HEADER.match(lines[start]):
            start += 1
        return _clean(lines[start:])

    for i, line in enumerate(lines):
        m = _REGION.match(line)
        if m and m.group(1) == region:
            depth, body = 1, []
            for inner in lines[i + 1 :]:
                if _REGION.match(inner):
                    depth += 1
                elif _END.match(inner):
                    depth -= 1
                    if depth == 0:
                        break
                body.append(inner)
            else:
                raise SnippetError(f"region {region!r} in {path} has no '# endregion'")
            code = _clean(body)
            if not code:
                raise SnippetError(f"region {region!r} in {path} is empty")
            return code
    raise SnippetError(f"region {region!r} not found in {path}")


def opa_eval(query: str, files: Sequence[str], input: dict | None = None) -> Any:
    """Evaluate ``query`` with OPA; return its value, or "undefined"."""
    opa = shutil.which("opa")
    if not opa:
        raise SnippetError("opa not found on PATH (install OPA 1.23.0)")
    cmd = [opa, "eval", "-f", "json"]
    for f in files:
        cmd += ["-d", str(REPO / f)]
    if input is not None:
        cmd.append("--stdin-input")
    cmd.append(query)
    proc = subprocess.run(
        cmd,
        input=json.dumps(input) if input is not None else None,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise SnippetError(f"opa eval {query!r} failed:\n{proc.stderr.strip()}")
    result = json.loads(proc.stdout).get("result") or []
    if not result:
        return "undefined"
    return result[0]["expressions"][0]["value"]
