from pathlib import Path
import pytest

from decomp.tools.binary import Binary
from decomp.tools.ghidra_export import parse_functions
from decomp.tools.swigsig import recover_signatures, fmt_to_ctypes

STBC = "/Users/mward/Documents/Projects/bc_dauntless/game/stbc.exe"
DECOMP_DIR = Path("reference/decompiled")
METHODS = Path("tools/abi_export/stbc_methods.csv")


def test_fmt_to_ctypes_basic():
    assert fmt_to_ctypes("iif") == ["int", "int", "float"]
    assert fmt_to_ctypes("s") == ["char *"]
    assert fmt_to_ctypes("") == []


def test_fmt_to_ctypes_ignores_separators():
    assert fmt_to_ctypes("ii:Foo_Bar") == ["int", "int"]
    assert fmt_to_ctypes("i|f") == ["int", "float"]


@pytest.fixture(scope="module")
def sigs():
    b = Binary(STBC)
    return recover_signatures(parse_functions(DECOMP_DIR), METHODS, b)


def test_recovers_all_swig_wrappers(sigs):
    # Driven by the swig_* functions themselves (~3,976), not the CSV subset.
    assert len(sigs) > 3500, f"only recovered {len(sigs)} wrappers"


def test_known_getter_signature(sigs):
    # swig_ShipClass_GetHull reads format "O:ShipClass_GetHull" -> self only.
    # (This symbol is NOT in the CSV, proving we drive from the binary.)
    s = sigs.get("ShipClass_GetHull")
    assert s is not None
    assert s.argfmt == "O:ShipClass_GetHull"
    assert s.cpp_args == []


def test_constructor_signature_recovers_arg_types(sigs):
    # swig_new_NiPoint3 reads format "fff:new_NiPoint3" -> three floats, no self.
    s = sigs.get("new_NiPoint3")
    assert s is not None
    assert s.cpp_args == ["float", "float", "float"]


def test_csv_attributes_class_where_available(sigs):
    # ArtificialIntelligence_GetID is in the CSV -> class attributed.
    s = sigs.get("ArtificialIntelligence_GetID")
    assert s is not None
    assert s.cls == "ArtificialIntelligence"
    assert s.method == "GetID"


def test_most_signatures_carry_a_format(sigs):
    with_fmt = sum(1 for s in sigs.values() if s.argfmt)
    assert with_fmt > 2500, f"only {with_fmt} wrappers carry a format string"
