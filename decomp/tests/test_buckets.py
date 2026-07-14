import pytest
from decomp.tools.buckets import classify, MODULE_BANDS


def test_bands_are_contiguous_and_ordered():
    for (lo, hi, _, _), (nlo, _, _, _) in zip(MODULE_BANDS, MODULE_BANDS[1:]):
        assert lo < hi, f"band 0x{lo:08X} is inverted"
        assert hi == nlo, f"gap/overlap between 0x{hi:08X} and 0x{nlo:08X}"


@pytest.mark.parametrize(
    "addr,bucket,module",
    [
        (0x00401000, "game",       "utopia"),      # first function in .text
        (0x005AFD70, "game",       "utopia"),      # ApplyDamageAtPoint
        (0x00458770, "game",       "utopia"),      # NiObject::GetRTTI COMDAT — lands in the GAME band
        (0x0069F2A0, "game",       "utopia"),      # MultiplayerGame_ReceiveMessage — game logic, second game block
        (0x00648040, "swig",       "swig_tg"),     # SWIG cast thunk block
        (0x0074A560, "python",     "python152"),   # Python band start
        (0x00792000, "netimmerse", "NiAnimation"),
        (0x007BBD00, "netimmerse", "NiDirect3D"),
        (0x007E6810, "netimmerse", "NiMain"),
        (0x0086F000, "crt",        "msvcrt"),
    ],
)
def test_known_addresses_classify_correctly(addr, bucket, module):
    assert classify(addr) == (bucket, module)


def test_comdat_caveat_is_documented():
    # This is the trap: NiObject::GetRTTI is NI code sitting in the game band,
    # because the header-inline COMDAT was kept from a game .obj. Address-based
    # classification CANNOT see through this. The bucket is a link-order fact,
    # not an authorship fact.
    import decomp.tools.buckets as m
    assert "COMDAT" in m.__doc__
