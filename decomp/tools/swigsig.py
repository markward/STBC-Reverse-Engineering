"""Recover typed C++ method signatures from the SWIG wrapper functions.

tools/abi_export/ gives us 2,519 Class::method names but NO TYPES — and the live
game confirms why: q13d_signatures.txt reports `methods_with_nonempty_doc = 0`.
The shipped build stripped every docstring, and Python 1.5.2 method objects carry
no signature data at runtime. So types are NOT introspectable; they survive ONLY
in each wrapper's PyArg_ParseTuple format string.

Crucially, that format string is NOT an inline "O" literal in the decompiled body.
Ghidra renders it as a string-literal symbol carrying the .data address, e.g.

    PyArg_ParseTuple(param_2, s_O_ShipClass_GetHull_00940944, &local_4)

The bytes at 0x00940944 are "O:ShipClass_GetHull" — format chars before ':',
function name after. We resolve the address and read the real string from .data.

Format-char -> C type (Python 1.5.2):
    i int   l long   h short   b/c char   f float   d double   s char*   O PyObject*
The leading 'O' of an instance method is `self` and is dropped; constructors
(new_X) and static functions have no self.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

from decomp.tools.binary import Binary
from decomp.tools.ghidra_export import GhidraFunc

FMT_MAP = {
    "i": "int", "l": "long", "h": "short", "b": "char", "c": "char",
    "f": "float", "d": "double", "s": "char *", "O": "PyObject *",
}
SEPARATORS = "|()"

# The address is the trailing 8 hex of the format string's Ghidra symbol. It may
# be spelled s_<text>_<addr>, DAT_<addr>, or &DAT_<addr>.
PARSETUPLE_RE = re.compile(r"PyArg_ParseTuple\([^,]+,\s*(?:&)?[A-Za-z_]\w*?_([0-9a-fA-F]{8})\b")
BUILDVALUE_RE = re.compile(r"Py_BuildValue\(\s*(?:&)?[A-Za-z_]\w*?_([0-9a-fA-F]{8})\b")


@dataclass
class Signature:
    c_symbol: str
    cls: str          # "" when the CSV can't attribute a class
    method: str
    argfmt: str = ""
    retfmt: str = ""
    cpp_args: list[str] = field(default_factory=list)
    cpp_ret: str = "void"


def fmt_to_ctypes(fmt: str) -> list[str]:
    """Convert a PyArg_ParseTuple format string to a list of C types."""
    fmt = fmt.split(":", 1)[0]  # strip the trailing ':FunctionName'
    return [FMT_MAP[ch] for ch in fmt if ch not in SEPARATORS and ch in FMT_MAP]


def _read_cstr(b: Binary, va: int, maxlen: int = 128) -> str | None:
    lo, hi = b.data.va, b.data.va + b.data.vsize
    if not (lo <= va < hi):
        return None
    raw = b.read_va(va, maxlen)
    end = raw.find(b"\0")
    return raw[: end if end >= 0 else maxlen].decode("latin1")


def _load_class_map(methods_csv: Path) -> dict[str, tuple[str, str]]:
    """c_symbol -> (owning_class, method), from the full method join. Best-effort
    class attribution; covers ~2,519 of the ~3,976 swig wrappers."""
    out = {}
    with open(methods_csv, newline="") as fh:
        for row in csv.DictReader(fh):
            cs = row["c_symbol"]
            if cs not in out and row["owning_class"]:
                out[cs] = (row["owning_class"], row["method"])
    return out


def recover_signatures(
    funcs: list[GhidraFunc], methods_csv: Path, b: Binary
) -> dict[str, Signature]:
    """Driven by the actual swig_* functions in the export (ground truth of what
    exists). The format string is read from .data for EVERY wrapper; class/method
    are attributed from the CSV where possible, else parsed from the symbol name."""
    class_map = _load_class_map(Path(methods_csv))

    out: dict[str, Signature] = {}
    for fn in funcs:
        if not (fn.name.startswith("swig_") or fn.name.startswith("_wrap_")):
            continue
        c_symbol = fn.name.split("_", 1)[1]  # drop the swig_/_wrap_ prefix

        cls, method = class_map.get(c_symbol, ("", ""))
        if not cls and "_" in c_symbol:
            # Fallback: split Class_Method on the first underscore. Imperfect
            # (classes/methods contain underscores) but better than nothing.
            cls, method = c_symbol.split("_", 1)
        sig = Signature(c_symbol=c_symbol, cls=cls, method=method or c_symbol)

        m = PARSETUPLE_RE.search(fn.body)
        if m:
            fmt = _read_cstr(b, int(m.group(1), 16))
            if fmt is not None:
                sig.argfmt = fmt
                types = fmt_to_ctypes(fmt)
                # Instance methods pass `self` as a leading 'O'; constructors
                # (new_X) and statics do not.
                if not c_symbol.startswith("new_") and types and types[0] == "PyObject *":
                    types = types[1:]
                sig.cpp_args = types

        m = BUILDVALUE_RE.search(fn.body)
        if m:
            ret = _read_cstr(b, int(m.group(1), 16))
            if ret is not None:
                sig.retfmt = ret
                rets = fmt_to_ctypes(ret)
                sig.cpp_ret = rets[0] if rets else "void"

        out[c_symbol] = sig
    return out
