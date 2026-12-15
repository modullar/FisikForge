import pytest

import memory
import parts
import rules


def test_baseline_picks_thickness():
    part = parts.load_part("BR-207")
    chosen, total = rules.pick(rules.by_saving(rules.candidates_for(part)), part["cost_target_pct"])
    assert [c.id for c in chosen] == ["thickness_3_to_2"]
    assert total == 18


def test_bent_flange_only_for_welded_gusset():
    part = dict(parts.load_part("BR-207"), construction="bent flange")
    assert "gusset_to_bent_flange" not in [c.id for c in rules.candidates_for(part)]


def test_pick_stops_at_target():
    chosen, total = rules.pick([rules.BY_ID["gusset_to_bent_flange"], rules.BY_ID["laser_to_punching"],
                                rules.BY_ID["flatness_0.2_to_0.5"]], 15)
    assert total == 15 and len(chosen) == 2


@pytest.mark.parametrize("bad", ["", "BR-20", "../.env", "BR-207.json", "br-207", "BR-999"])
def test_bad_part_ids_rejected(bad):
    with pytest.raises(memory.AppError):
        parts.load_part(bad)


@pytest.mark.parametrize("field,value", [("batch", "500"), ("thickness_mm", True), ("cost_target_pct", 0)])
def test_bad_part_data_rejected(field, value):
    part = dict(parts.load_part("BR-207"), **{field: value})
    with pytest.raises(memory.AppError):
        parts.validate_part(part)
