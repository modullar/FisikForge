"""Recall from memory, judge each candidate, build the proposal."""
import parts
import rules
import verdicts

PROPOSER_DATASETS = ("ecr", "supplier", "feedback", "reviews")
DEFAULT_STRATEGY = "a"


def broad_query(part):
    return (
        f"What design changes were tried on parts similar to {parts.summary(part)}, "
        "and what were the outcome and reason?"
    )


def assess(part, datasets=PROPOSER_DATASETS, strategy=DEFAULT_STRATEGY, recall=None, llm=verdicts.call_llm):
    """Return one result per candidate: verdict, reason, sources, recalled snippets."""
    if recall is None:
        import memory

        recall = memory.recall
    candidates = rules.candidates_for(part)
    summary = parts.summary(part)
    recalled = recall(broad_query(part), list(datasets), context_only=True)
    judged = verdicts.judge(summary, candidates, recalled, llm)
    return [_result(c, judged[c.id], recalled) for c in candidates]


def _result(candidate, verdict, recalled):
    return {
        **verdict,
        "change": candidate.change,
        "saving_pct_toy": candidate.saving_pct,
        "snippets": snippets(recalled, verdict["sources"]),
    }


def snippets(recalled, sources, limit=500):
    """The recalled lines that mention a cited source, with their dataset name."""
    found = []
    keys = [s.split()[0].strip(",.:").upper() for s in sources if s.upper().startswith("ECR-")]
    wants_email = any("mail" in s.lower() or "supplier" in s.lower() for s in sources)
    wants_note = any("note" in s.lower() or "engineer" in s.lower() for s in sources)
    for item in recalled:
        lines = [line.strip() for line in item["text"].splitlines() if line.strip()]
        hits = [line for line in lines if any(line.upper().startswith(k) for k in keys)]
        if not hits and wants_email and item["dataset"].endswith("supplier"):
            hits = [line for line in lines if "flange" in line or "flatness" in line]
        if not hits and wants_note and item["dataset"].endswith("feedback"):
            hits = [line for line in lines if "reason" in line.lower()]
        if hits:
            found.append({"dataset": item["dataset"], "text": " ".join(dict.fromkeys(hits))[:limit]})
    return found
