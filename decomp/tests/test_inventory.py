import pytest
from decomp.tools.inventory import Inventory


@pytest.fixture
def inv(tmp_path):
    i = Inventory(tmp_path / "t.db")
    i.create_schema()
    return i


def test_schema_starts_empty(inv):
    assert inv.count() == 0


def test_upsert_and_get(inv):
    inv.upsert_function(addr=0x005AFD70, name="FUN_005afd70", size=0x120, bucket="game")
    row = inv.get(0x005AFD70)
    assert row["name"] == "FUN_005afd70"
    assert row["bucket"] == "game"
    assert row["status"] == "todo"
    assert row["match_pct"] == 0.0


def test_upsert_is_idempotent(inv):
    for _ in range(3):
        inv.upsert_function(addr=0x1000, name="f", size=4, bucket="game")
    assert inv.count() == 1


def test_upsert_updates_existing(inv):
    inv.upsert_function(addr=0x1000, name="f", size=4, bucket="game")
    inv.upsert_function(addr=0x1000, name="Ship::Fire", size=4, bucket="game", status="matched", match_pct=100.0)
    row = inv.get(0x1000)
    assert row["name"] == "Ship::Fire"
    assert row["status"] == "matched"
    assert row["match_pct"] == 100.0


def test_count_by_bucket(inv):
    inv.upsert_function(addr=1, name="a", size=1, bucket="game")
    inv.upsert_function(addr=2, name="b", size=1, bucket="game")
    inv.upsert_function(addr=3, name="c", size=1, bucket="crt")
    assert inv.count_by_bucket() == {"game": 2, "crt": 1}
