"""Engineer decisions stored as memory."""
import datetime

import memory
import parts
import rules

DATASET = "feedback"
DECISIONS = {"accept": "ACCEPTED", "reject": "REJECTED"}
MAX_REASON = 500


def build_note(part_id, change_id, decision, reason, today=None):
    """Validate the input and return the note text."""
    part = parts.load_part(part_id)
    if change_id not in rules.BY_ID:
        raise memory.AppError(f"Unknown change. Known: {', '.join(rules.BY_ID)}")
    if decision not in DECISIONS:
        raise memory.AppError("Decision must be 'accept' or 'reject'.")
    reason = " ".join((reason or "").split())
    if not reason:
        raise memory.AppError("Reason must not be empty.")
    if len(reason) > MAX_REASON:
        raise memory.AppError(f"Reason is longer than {MAX_REASON} characters.")
    day = (today or datetime.date.today()).isoformat()
    return (
        f"Engineer note, {day}. Part {part['part_id']} ({parts.summary(part)}). "
        f"Change: {rules.BY_ID[change_id].change} ({change_id}). Decision: {DECISIONS[decision]}. Reason: {reason}"
    )


def add(part_id, change_id, decision, reason, dataset=DATASET):
    note = build_note(part_id, change_id, decision, reason)
    memory.remember(note, dataset)
    return note


def reset(dataset=DATASET):
    return memory.forget(dataset)
