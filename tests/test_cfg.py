from core.cfg import merge_cfg_texts, parse_cfg


def test_parse_and_merge_non_overlapping():
    a = """Player : struct.begin
   SID = Player
   Jump = 4.0
struct.end
"""
    b = """Stalker : struct.begin
   SID = Stalker
   Jump = 2.0
struct.end
"""
    merged, conflicts = merge_cfg_texts([a, b])
    assert not conflicts
    assert merged is not None
    assert "Player" in merged and "Stalker" in merged


def test_merge_same_struct_same_values():
    a = """Player : struct.begin {bpatch}
   Jump = 4.0
struct.end
"""
    merged, conflicts = merge_cfg_texts([a, a])
    assert conflicts == []
    assert merged is not None
    assert merged.count("Player") == 1


def test_merge_conflict_on_field():
    a = """Player : struct.begin
   Jump = 4.0
struct.end
"""
    b = """Player : struct.begin
   Jump = 8.0
struct.end
"""
    merged, conflicts = merge_cfg_texts([a, b])
    assert merged is None
    assert any("Jump" in c for c in conflicts)


def test_parse_nested():
    text = """Player : struct.begin
   StaminaPerAction : struct.begin {bpatch}
      Sprint = 1.5
   struct.end
struct.end
"""
    tree = parse_cfg(text)
    assert tree[0].name == "Player"
    assert tree[0].children[0].fields["Sprint"] == "1.5"
