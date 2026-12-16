"""Recall from memory, judge each candidate, build the proposal."""
import re

import memory
import parts
import rules
import tenancy
import verdicts

PROPOSER_DATASETS = ("ecr", "supplier", "feedback", "reviews")
DEFAULT_STRATEGY = "a"


def broad_query(part):
    return (
        f"What design changes were tried on parts similar to {parts.summary(part)}, "
        "and what were the outcome and reason?"
    )


def candidate_query(candidate):
    return (
        f"Has {candidate.change} been tried on a part with {candidate.features}? "
        "What were the outcome and reason?"
    )


def reviewer_notes(recalled, part_id):
    """Reviewer lines for this part found in recalled memory."""
    lines = [line for item in recalled if item["dataset"].endswith("reviews") for line in source_lines(item["text"])]
    return list(dict.fromkeys(l for l in lines if l.startswith("Reviewer note") and f"Part {part_id}." in l))


def assess(part, datasets=None, strategy=DEFAULT_STRATEGY, tenant=tenancy.DEFAULT,
           recall=None, llm=verdicts.call_llm, notes=None):
    """Return one result per candidate: verdict, reason, sources, recalled snippets.

    Reviewer notes found in memory are appended to `notes` if given.
    """
    recall = recall or memory.recall
    if datasets is None:
        datasets = tenancy.datasets(PROPOSER_DATASETS, tenant)

    def remembered(query):
        try:
            found = recall(query, list(datasets), context_only=True)
        except memory.MemoryNotLoaded:
            if tenant == tenancy.DEFAULT:
                raise
            return []  # another tenant with nothing stored has no precedents
        if notes is not None:
            notes.extend(n for n in reviewer_notes(found, part["part_id"]) if n not in notes)
        return found

    def judge(chosen, recalled):
        if recalled:
            return verdicts.judge(summary, chosen, recalled, llm)
        return {c.id: {"candidate": c.id, "verdict": "no_precedent",
                       "reason": "No memory for this tenant.", "sources": []} for c in chosen}

    if strategy not in ("a", "b"):
        raise ValueError(f"unknown strategy {strategy}")
    candidates = rules.candidates_for(part)
    summary = parts.summary(part)
    if strategy == "a":
        recalled = remembered(broad_query(part))
        judged = judge(candidates, recalled)
        return [_result(c, judged[c.id], recalled) for c in candidates]
    results = []
    for candidate in candidates:
        recalled = remembered(candidate_query(candidate))
        judged = judge([candidate], recalled)
        results.append(_result(candidate, judged[candidate.id], recalled))
    return results


def _result(candidate, verdict, recalled):
    return {
        **verdict,
        "change": candidate.change,
        "saving_pct_toy": candidate.saving_pct,
        "snippets": snippets(recalled, verdict["sources"]),
    }


def source_lines(context):
    """The stored text lines in a recalled graph context, without the query header and graph edges."""
    blocks = re.findall(r"__node_content_start__(.*?)__node_content_end__", context, re.S)
    text = "\n".join(blocks) if blocks else context
    return list(dict.fromkeys(line.strip() for line in text.splitlines() if line.strip()))


def snippets(recalled, sources, limit=500):
    """The recalled lines that back a cited source, with their dataset name."""
    ecr_ids = [m.upper() for s in sources for m in re.findall(r"ECR-\d+", s, re.I)]
    wants_email = any("mail" in s.lower() or "supplier" in s.lower() for s in sources)
    wants_note = any("note" in s.lower() or "engineer" in s.lower() for s in sources)
    found = []
    for item in recalled:
        lines = source_lines(item["text"])
        hits = [line for i in ecr_ids for line in lines if line.upper().startswith(i + ",")]
        if not hits and wants_email and item["dataset"].endswith("supplier"):
            hits = [line for line in lines if line.startswith("We ")] or lines[:3]
        if not hits and wants_note and item["dataset"].endswith(("feedback", "reviews")):
            hits = [line for line in lines if "reason" in line.lower()] or lines[:3]
        if hits:
            found.append({"dataset": item["dataset"], "text": " ".join(dict.fromkeys(hits))[:limit]})
    return found


def build_proposal(part, results):
    """Supported changes first, then no_precedent ones for review. Blocked and unknown never enter."""
    target = part["cost_target_pct"]
    chosen, total = [], 0
    for wanted in ("supported", "no_precedent"):
        pool = sorted((r for r in results if r["verdict"] == wanted), key=lambda r: -r["saving_pct_toy"])
        for result in pool:
            if total >= target:
                break
            chosen.append(
                {
                    "candidate": result["candidate"],
                    "saving_pct_toy": result["saving_pct_toy"],
                    "needs_engineer_review": wanted == "no_precedent",
                }
            )
            total += result["saving_pct_toy"]
    return {
        "part_id": part["part_id"],
        "cost_target_pct": target,
        "changes": chosen,
        "total_saving_pct_toy": total,
        "target_met": total >= target,
        "note": rules.TOY_NOTE,
        "verdicts": results,
    }


def apply_decisions(part, proposal, decisions):
    """A new proposal where the engineer's choices count. decisions: {change_id: (accept|reject, reason)}."""
    results = [dict(r) for r in proposal["verdicts"]]
    for result in results:
        decision, reason = decisions.get(result["candidate"], (None, ""))
        if decision == "reject":
            result.update(verdict="blocked", reason=f"Rejected by you: {reason}", sources=["your decision"])
    updated = build_proposal(part, results)
    return {**proposal, **updated}
