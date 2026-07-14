"""Parse the Ghidra C export in reference/decompiled/*.c into a function list.

Works offline. Ghidra MCP is reserved for the game-reverse-engineer agent, so
every Phase 0 tool reads this export instead of talking to a live Ghidra.

NOTE: the NN_*.c filenames are FICTIONAL. They are fixed address slices with
aspirational names (07_audio_input.c is mostly SWIG wrappers). Never treat the
filename as a semantic label.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

BANNER = re.compile(r"^// ====== 0x([0-9a-fA-F]{8})\s+(\S+) ======\s*$", re.M)


@dataclass(frozen=True)
class GhidraFunc:
    addr: int
    name: str
    body: str
    source_file: str


def parse_functions(decomp_dir: Path) -> list[GhidraFunc]:
    out: list[GhidraFunc] = []
    for path in sorted(Path(decomp_dir).glob("*.c")):
        text = path.read_text(errors="replace")
        matches = list(BANNER.finditer(text))
        for i, m in enumerate(matches):
            start = m.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            out.append(
                GhidraFunc(
                    addr=int(m.group(1), 16),
                    name=m.group(2),
                    body=text[start:end].strip(),
                    source_file=path.name,
                )
            )
    out.sort(key=lambda f: f.addr)
    return out
