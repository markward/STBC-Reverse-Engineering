import re
from pathlib import Path

INC = Path("decomp/include/Ni")


def read(name: str) -> str:
    p = INC / name
    assert p.exists(), f"{p} not written"
    return p.read_text()


def test_refcount_assignment_is_inc_before_dec():
    """The binary's smart-pointer assignment increments the NEW object before
    decrementing the OLD one — self-assignment-safe, NO explicit `this != &other`
    guard. Reversing it, or adding the guard, mismatches thousands of sites."""
    src = read("NiSmartPointer.h")
    op = src[src.index("operator=(T* pkObject)"):]
    op = op[:op.index("return *this;")]
    assert op.index("IncRefCount") < op.index("DecRefCount"), \
        "IncRefCount must precede DecRefCount in operator="
    assert "&other" not in op and "this !=" not in op, \
        "no self-assignment guard exists in the original"


def test_operator_new_routes_to_nialloc_not_crt():
    """Factories compile to `push <size>; call NiAlloc` — a class-scoped operator
    new. If new routes to the CRT, EVERY construction site mismatches."""
    src = read("NiMemManager.h")
    assert "NiAlloc" in src
    assert "operator new" in src
    # operator new's body must call NiAlloc, not malloc. Check the actual body,
    # not prose (the word "malloc" legitimately appears in a warning comment).
    body = src[src.index("operator new"):]
    body = body[:body.index("}")]
    assert "NiAlloc" in body, "operator new body must call NiAlloc"
    assert "malloc(" not in body, "operator new must not route to the CRT"


def test_nialloc_address_is_cited():
    src = read("NiMemManager.h")
    assert "0x00717840" in src, "NiAlloc address must be cited for reccmp"


def test_nipoint3_documents_no_nrvo_and_no_reassociation():
    src = read("NiPoint3.h")
    assert "NRVO" in src, "the no-NRVO constraint must be documented"
    assert "reassociat" in src.lower(), "the no-reassociation constraint must be documented"


def test_nipoint3_layout_is_three_floats():
    src = read("NiPoint3.h")
    assert re.search(r"float\s+x;", src) and re.search(r"float\s+z;", src)


def test_every_foundation_header_exists():
    for f in ("NiMemManager.h", "NiRefObject.h", "NiSmartPointer.h", "NiPoint3.h", "NiTArray.h"):
        assert (INC / f).exists(), f"{f} missing"


def test_foundation_doc_cites_evidence():
    doc = (INC / "FOUNDATION.md").read_text()
    addrs = re.findall(r"0x[0-9a-fA-F]{6,8}", doc)
    assert len(addrs) >= 5, "FOUNDATION.md must cite at least 5 binary addresses"
