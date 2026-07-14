"""PE reader for the pinned STBC target binary."""
from __future__ import annotations

import hashlib
import struct
from dataclasses import dataclass
from pathlib import Path

STBC_MD5 = "214c7978057557d51ba61881e3b4dc8c"
IMAGE_BASE = 0x400000


@dataclass(frozen=True)
class Section:
    name: str
    va: int
    vsize: int
    raw_ptr: int
    raw_size: int

    def contains_va(self, va: int) -> bool:
        return self.va <= va < self.va + self.vsize


class Binary:
    """Loads stbc.exe and refuses to load anything else.

    The md5 guard is not paranoia: a matching decomp is defined relative to one
    exact binary. Silently analysing a different variant would corrupt every
    downstream artifact.
    """

    def __init__(self, path: str | Path, *, require_md5: str | None = STBC_MD5):
        self.path = Path(path)
        # NOTE: raw bytes are `self.raw`, NOT `self.data`. `.data` is the .data
        # SECTION (see the property below). Keeping these distinct matters —
        # every tool downstream reads `b.raw` for bytes and `b.data.va` for the
        # section base, and conflating them is a silent, confusing bug.
        self.raw = self.path.read_bytes()
        self.md5 = hashlib.md5(self.raw).hexdigest()
        if require_md5 and self.md5 != require_md5:
            raise ValueError(
                f"{self.path} is not the pinned STBC binary "
                f"(md5 {self.md5}, expected {require_md5})"
            )
        self.sections = self._parse_sections()
        self._by_name = {s.name: s for s in self.sections}

    def _parse_sections(self) -> list[Section]:
        pe = struct.unpack_from("<I", self.raw, 0x3C)[0]
        nsec = struct.unpack_from("<H", self.raw, pe + 6)[0]
        opt_size = struct.unpack_from("<H", self.raw, pe + 20)[0]
        table = pe + 24 + opt_size
        out = []
        for i in range(nsec):
            off = table + i * 40
            name = self.raw[off : off + 8].rstrip(b"\0").decode("ascii")
            vsize, vaddr, raw_size, raw_ptr = struct.unpack_from("<IIII", self.raw, off + 8)
            out.append(Section(name, vaddr + IMAGE_BASE, vsize, raw_ptr, raw_size))
        return out

    @property
    def text(self) -> Section:
        return self._by_name[".text"]

    @property
    def data(self) -> Section:
        """The .data SECTION. Raw file bytes are `self.raw`."""
        return self._by_name[".data"]

    @property
    def rdata(self) -> Section:
        return self._by_name[".rdata"]

    def section_for_va(self, va: int) -> Section | None:
        for s in self.sections:
            if s.contains_va(va):
                return s
        return None

    def va_to_off(self, va: int) -> int:
        s = self.section_for_va(va)
        if s is None:
            raise ValueError(f"VA 0x{va:08X} is not in any section")
        return s.raw_ptr + (va - s.va)

    def off_to_va(self, off: int) -> int:
        for s in self.sections:
            if s.raw_ptr <= off < s.raw_ptr + s.raw_size:
                return s.va + (off - s.raw_ptr)
        raise ValueError(f"file offset 0x{off:X} is not in any section")

    def read_va(self, va: int, n: int) -> bytes:
        off = self.va_to_off(va)
        return self.raw[off : off + n]

    def u32_va(self, va: int) -> int:
        return struct.unpack_from("<I", self.read_va(va, 4))[0]
