"""Load and validate part descriptions."""
import json
import re

import memory

PARTS_DIR = memory.ROOT / "parts"
PART_ID = re.compile(r"BR-\d{3}")
FIELDS = {
    "part_id": str,
    "part_type": str,
    "thickness_mm": (int, float),
    "material": str,
    "construction": str,
    "flatness_mm": (int, float),
    "zone": str,
    "holes": int,
    "hole_process": str,
    "flange_available_mm": (int, float),
    "batch": int,
    "cost_target_pct": (int, float),
}


def list_parts():
    return sorted(p.stem for p in PARTS_DIR.glob("*.json") if PART_ID.fullmatch(p.stem))


def validate_part(data):
    if not isinstance(data, dict):
        raise memory.AppError("Part file must hold a JSON object.")
    for field, kind in FIELDS.items():
        value = data.get(field)
        if not isinstance(value, kind) or isinstance(value, bool):
            raise memory.AppError(f"Part field '{field}' is missing or has the wrong type.")
    if not 0 < data["cost_target_pct"] < 100:
        raise memory.AppError("cost_target_pct must be between 0 and 100.")
    return data


def load_part(part_id):
    # The pattern check also blocks path traversal.
    if not PART_ID.fullmatch(part_id or ""):
        raise memory.AppError("Part id must look like BR-207.")
    path = PARTS_DIR / f"{part_id}.json"
    if not path.is_file():
        raise memory.AppError(f"Unknown part {part_id}. Known: {', '.join(list_parts())}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise memory.AppError(f"parts/{part_id}.json is not valid JSON.")
    return validate_part(data)


def summary(part):
    return (
        f"{part['part_type']}, {part['thickness_mm']} mm stainless {part['material']}, "
        f"{part['construction']}, mounting face flatness {part['flatness_mm']} mm, {part['zone']} zone, "
        f"{part['holes']} holes made by {part['hole_process']}, available flange length "
        f"{part['flange_available_mm']} mm, batch {part['batch']}"
    )
