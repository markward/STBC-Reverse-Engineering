import pytest
from decomp.tools.genclass import ClassInfo, VirtualSlot, emit_class


def test_emits_virtuals_in_slot_order():
    cls = ClassInfo(
        name="NiObject",
        bases=[],
        virtuals=[
            VirtualSlot(0, "GetRTTI", "const NiRTTI *", [], 0x00458770),
            VirtualSlot(1, "CreateClone", "NiObject *", [], 0x00458780),
            VirtualSlot(2, "ProcessClone", "void", ["NiCloningProcess &"], 0x00438FF0),
        ],
        size=0x08,
    )
    src = emit_class(cls)
    i0, i1, i2 = src.index("GetRTTI"), src.index("CreateClone"), src.index("ProcessClone")
    assert i0 < i1 < i2


def test_slot_order_is_taken_even_when_input_is_shuffled():
    """The guarantee that matters: declaration order == slot order regardless of
    input order. If a caller hands slots out of order, we still emit slot order."""
    cls = ClassInfo(
        name="X", bases=[],
        virtuals=[
            VirtualSlot(2, "Third", "void", []),
            VirtualSlot(0, "First", "void", []),
            VirtualSlot(1, "Second", "void", []),
        ],
    )
    src = emit_class(cls)
    assert src.index("First") < src.index("Second") < src.index("Third")


def test_emits_reccmp_vtable_annotation():
    cls = ClassInfo(name="NiObject", bases=[], virtuals=[], size=0x08, vtable_va=0x0088857C)
    src = emit_class(cls)
    assert "// VTABLE: STBC 0x0088857c" in src


def test_emits_function_address_annotations():
    cls = ClassInfo(
        name="NiObject", bases=[], size=0x08,
        virtuals=[VirtualSlot(0, "GetRTTI", "const NiRTTI *", [], 0x00458770)],
    )
    src = emit_class(cls)
    assert "// FUNCTION: STBC 0x00458770" in src


def test_emits_size_assert():
    cls = ClassInfo(name="NiNode", bases=["NiAVObject"], virtuals=[], size=0xE8)
    src = emit_class(cls)
    assert "0xE8" in src
    assert "sizeof(NiNode)" in src


def test_single_inheritance_emits_one_base():
    cls = ClassInfo(name="NiNode", bases=["NiAVObject"], virtuals=[], size=0xE8)
    src = emit_class(cls)
    assert "class NiNode : public NiAVObject" in src


def test_header_warns_against_gamebryo_order():
    cls = ClassInfo(name="X", bases=[], virtuals=[])
    src = emit_class(cls)
    assert "Gamebryo" in src  # the load-bearing warning must survive into output
