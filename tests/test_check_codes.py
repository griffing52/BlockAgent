"""One minimal build per checker code: each broken build triggers the code, and a close variant does not.

PYTHONPATH=src python -m pytest tests -q
"""
import pytest

from blockagent import Build, CheckError, check


def cottage(door=True, window=True, light=True):
    """A 7x5x7 plank shell with a south door, a window and a lantern; passes `check` with no findings."""
    b = Build("cottage", size=(12, 10, 12))
    b.box((2, 0, 2), (8, 4, 8), "oak_planks")
    if door:
        b.door((5, 1, 8), facing="south")
    if window:
        b.fill((4, 2, 2), (5, 2, 2), "glass_pane")
    if light:
        b.set((5, 3, 5), "lantern")
    return b


def errors(b, **kw):
    return {f.code for f in check(b, **kw).errors}


def warnings(b, **kw):
    return {f.code for f in check(b, **kw).warnings}


def test_baseline_cottage_is_clean():
    r = check(cottage())
    assert r.ok and not r.findings, str(r)


# ------------------------------------------------------------------ errors
def test_empty():
    r = check(Build(size=(4, 4, 4)))
    assert [f.code for f in r.findings] == ["empty"] and not r.ok
    b = Build(size=(4, 4, 4))
    b.set((0, 0, 0), "stone")
    assert "empty" not in errors(b)


def test_door_half_lower_without_upper():
    b = cottage(door=False)
    b.clear((5, 1, 8), (5, 2, 8))
    b.set((5, 1, 8), "oak_door[facing=south,half=lower]")
    assert errors(b) == {"door_half"}
    f = check(b).errors[0]
    assert f.at == (5, 1, 8) and "lower half" in f.message


def test_door_half_upper_without_lower():
    b = cottage(door=False)
    b.clear((5, 1, 8), (5, 2, 8))
    b.set((5, 2, 8), "oak_door[facing=south,half=upper]")
    assert errors(b) == {"door_half"}
    f = check(b).errors[0]
    assert f.at == (5, 2, 8) and "upper half" in f.message
    b.set((5, 1, 8), "oak_door[facing=south,half=lower]")  # completing the door clears it
    assert errors(b) == set()


def test_door_floating():
    b = cottage()
    b.clear((5, 0, 8), (5, 0, 8))  # the floor block under the door
    assert errors(b) == {"door_floating"}
    assert check(b).errors[0].at == (5, 1, 8)


def test_door_step():
    # A raised door: outside, two steps lead up to it; inside, the floor is dug out to the ground, two below it.
    b = Build("raised", size=(12, 10, 12))
    b.box((2, 0, 2), (8, 5, 8), "oak_planks")
    b.clear((3, 0, 3), (7, 0, 7))
    b.fill((5, 0, 9), (5, 1, 9), "cobblestone")
    b.set((5, 0, 10), "cobblestone")
    b.door((5, 2, 8), facing="south")
    assert errors(b) == {"door_step"}
    f = check(b).errors[0]
    assert f.at == (5, 2, 8) and "behind it" in f.message and "drop of 2" in f.message
    b.set((5, 0, 7), "cobblestone")  # one step inside the door
    assert errors(b) == set()


def test_door_sideways_and_blocked_are_distinct():
    b = cottage(door=False)
    b.door((5, 1, 8), facing="east")
    assert errors(b) >= {"door_sideways"} and "door_blocked" not in errors(b)
    b = cottage()
    b.fill((5, 1, 9), (5, 2, 9), "stone")
    assert "door_blocked" in errors(b) and "door_sideways" not in errors(b)


def test_floating_lists_five_groups_then_a_summary():
    b = cottage()
    for p in [(x, 8, 0) for x in (0, 2, 4, 6, 8, 10)] + [(0, 8, 11)]:
        b.set(p, "stone")  # seven single blocks in the air, none touching
    fl = [f for f in check(b).errors if f.code == "floating"]
    assert len(fl) == 6 and "2 more floating groups" in fl[-1].message


def test_unsupported_sand_on_a_block_is_fine():
    b = cottage()
    b.set((9, 0, 9), "stone")
    b.set((9, 1, 9), "sand")
    assert "unsupported" not in errors(b)


def test_not_enterable_reports_no_door():
    f = next(f for f in check(cottage(door=False)).errors if f.code == "not_enterable")
    assert "there is no door" in f.message and f.at is not None


# ---------------------------------------------------------------- warnings
def test_sealed_space():
    # A small empty attic of 3x3 floor cells on the cottage roof, with no way in and nothing in it.
    b = cottage()
    b.box((3, 4, 3), (7, 7, 7), "oak_planks")
    r = check(b)
    assert r.ok and {f.code for f in r.warnings} == {"sealed_space"}, str(r)
    assert next(f for f in r.warnings if f.code == "sealed_space").box[0][1] == 5
    b.set((5, 5, 3), "glass_pane")  # a window means someone is meant to be in there
    assert errors(b) == {"room_unreachable"}


def test_open_to_sky():
    b = Build("yard", size=(12, 10, 12))
    b.box((2, 0, 2), (8, 4, 8), "oak_planks")
    b.door((5, 1, 8), facing="south")
    b.fill((4, 2, 2), (5, 2, 2), "glass_pane")
    b.set((5, 3, 5), "lantern")
    b.walls((0, 0, 0), (11, 0, 11), "cobblestone")  # a one-high yard wall the player steps over
    r = check(b)
    assert r.ok and {f.code for f in r.warnings} == {"open_to_sky"}, str(r)
    assert "open_to_sky" not in warnings(cottage())


def test_open_to_sky_without_rooms_is_part_of_no_room():
    b = Build(size=(8, 4, 8))
    b.walls((1, 0, 1), (6, 2, 6), "stone")
    r = check(b)
    assert {f.code for f in r.findings} == {"no_room"}
    assert "no roof over them" in r.errors[0].message


def test_low_ceiling():
    b = cottage()
    b.fill((3, 2, 3), (7, 2, 5), "oak_planks")  # a shelf over half the room leaves one block of headroom
    r = check(b)
    assert r.ok and {f.code for f in r.warnings} == {"low_ceiling"}, str(r)


def test_no_windows():
    r = check(cottage(window=False))
    assert r.ok and {f.code for f in r.warnings} == {"no_windows"}, str(r)


def test_no_light():
    r = check(cottage(light=False))
    assert r.ok and {f.code for f in r.warnings} == {"no_light"}, str(r)


def test_no_door():
    b = cottage(door=False)
    b.clear((5, 1, 8), (5, 2, 8))  # an open gap instead of a door
    r = check(b)
    assert r.ok and {f.code for f in r.warnings} == {"no_door"}, str(r)


def test_room_warnings_need_a_room():
    b = Build(size=(6, 6, 6))
    b.fill((0, 0, 0), (5, 0, 5), "stone")  # a plain slab: no room, so no window, light or door warnings
    assert warnings(b) == set() and errors(b) == {"no_room"}


# ------------------------------------------------------------------ options
def test_strict_raises_with_the_report():
    with pytest.raises(CheckError) as e:
        check(cottage(door=False), strict=True)
    assert "not_enterable" in {f.code for f in e.value.report.errors}
    assert check(cottage(), strict=True).ok


def test_start_must_be_known():
    with pytest.raises(ValueError, match="start"):
        check(cottage(), start="roof")


def test_start_anywhere_seeds_from_standing_cells():
    # A cottage on a two-high plinth that fills the grid, as when cut out of a world: from the ground the player
    # cannot climb the plinth, but starting on top of it the door is reached.
    b = Build("cut", size=(12, 10, 12))
    b.fill((0, 0, 0), (11, 1, 11), "stone")
    b.box((2, 1, 2), (8, 5, 8), "oak_planks")
    b.door((5, 2, 8), facing="south")
    b.fill((4, 3, 2), (5, 3, 2), "glass_pane")
    b.set((5, 4, 5), "lantern")
    assert "not_enterable" in errors(b)
    assert errors(b, start="anywhere") == set()
    assert "not_enterable" in errors(cottage(door=False), start="anywhere")


def test_report_serialises():
    r = check(cottage(door=False))
    d = r.as_dict()
    assert d["ok"] is False and any(f["code"] == "not_enterable" for f in d["findings"])
    assert str(r).startswith("FAIL")
