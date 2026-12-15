import geometry
import parts


def names(model):
    return [s["name"] for s in model]


def test_current_part_has_welded_gusset_and_holes():
    model = geometry.build(parts.load_part("BR-207"))
    assert "welded gusset" in names(model)
    assert sum(n.startswith("hole") for n in names(model)) == 6


def test_bent_flange_replaces_gusset_and_welds():
    model = geometry.build(parts.load_part("BR-207"), ["gusset_to_bent_flange"])
    assert "bent flange 25 mm" in names(model)
    assert not any("weld" in n for n in names(model))


def test_faces_point_at_existing_vertices():
    for change in ([], ["thickness_3_to_2"], ["gusset_to_bent_flange"]):
        for s in geometry.build(parts.load_part("BR-310"), change):
            assert max(max(f) for f in s["faces"]) < len(s["vertices"])
    assert geometry.figure(geometry.build(parts.load_part("BR-207"))).data
