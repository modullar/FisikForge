"""Candidate design changes with TOY cost deltas. Not real cost estimates."""
from dataclasses import dataclass
from typing import Callable

TOY_NOTE = "Cost deltas are toy values for demonstration, not real estimates."


@dataclass(frozen=True)
class Candidate:
    id: str
    change: str  # plain words, used in memory queries
    features: str  # part features that matter for this change
    saving_pct: int  # toy value
    applies: Callable[[dict], bool]


CANDIDATES = (
    Candidate(
        "thickness_3_to_2",
        "reducing sheet thickness from 3 mm to 2 mm",
        "welded gusset, mounting face flatness 0.2 mm, washdown zone",
        18,
        lambda p: p["thickness_mm"] == 3,
    ),
    Candidate(
        "gusset_to_bent_flange",
        "replacing the welded gusset with a bent flange",
        "welded gusset, stainless sheet, press brake flange length",
        11,
        lambda p: p["construction"] == "welded gusset",
    ),
    Candidate(
        "material_1.4404_to_1.4301",
        "changing the material from stainless 1.4404 to 1.4301",
        "stainless 1.4404, washdown zone",
        9,
        lambda p: p["material"] == "1.4404",
    ),
    Candidate(
        "flatness_0.2_to_0.5",
        "relaxing mounting face flatness from 0.2 mm to 0.5 mm",
        "mounting face with a seal, washdown zone",
        6,
        lambda p: p["flatness_mm"] == 0.2,
    ),
    Candidate(
        "laser_to_punching",
        "making the hole pattern by punching instead of laser cutting",
        "laser-cut hole pattern, batch size",
        4,
        lambda p: p["hole_process"] == "laser cutting",
    ),
)
BY_ID = {c.id: c for c in CANDIDATES}


def candidates_for(part):
    return [c for c in CANDIDATES if c.applies(part)]


def pick(candidates, target_pct):
    """Greedy: take candidates in the order given until the target is met."""
    chosen, total = [], 0
    for candidate in candidates:
        if total >= target_pct:
            break
        chosen.append(candidate)
        total += candidate.saving_pct
    return chosen, total


def by_saving(candidates):
    return sorted(candidates, key=lambda c: c.saving_pct, reverse=True)
