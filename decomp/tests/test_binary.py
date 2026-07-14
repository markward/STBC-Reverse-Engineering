import pytest
from decomp.tools.binary import Binary, STBC_MD5

STBC = "/Users/mward/Documents/Projects/bc_dauntless/game/stbc.exe"


@pytest.fixture(scope="module")
def b():
    return Binary(STBC)


def test_md5_matches_pinned_target(b):
    assert b.md5 == STBC_MD5


def test_wrong_binary_is_rejected(tmp_path):
    fake = tmp_path / "fake.exe"
    fake.write_bytes(b"MZ" + b"\0" * 100)
    with pytest.raises(ValueError, match="not the pinned STBC binary"):
        Binary(str(fake))


def test_sections(b):
    names = [s.name for s in b.sections]
    assert names == [".text", ".rdata", ".data", ".rsrc", ".reloc"]
    assert b.text.va == 0x00401000
    assert b.text.vsize == 0x4869F2
    assert b.data.va == 0x008BB000
    assert b.rdata.va == 0x00888000


def test_va_offset_roundtrip(b):
    # For this PE, VA == file_offset + 0x400000 in every section.
    for va in (0x00401000, 0x00458770, 0x008BB000, 0x00975B08):
        assert b.off_to_va(b.va_to_off(va)) == va
        assert b.va_to_off(va) == va - 0x400000


def test_read_known_bytes(b):
    # The Python version string documented at .data 0x00975B08.
    assert b.read_va(0x00975B08, 5) == b"1.5.2"
