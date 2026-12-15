"""Design Memory: design-for-cost agent for sheet-metal parts."""
import argparse
import json
import sys

import ecr
import feedback
import memory
import parts
import proposer
import reviewer
import rules
import tenancy

SOURCES = {"ecr": "data/ecr_log.md", "supplier": "data/supplier_feedback.md"}
MAX_QUESTION = 500
ASK_DATASETS = (*proposer.PROPOSER_DATASETS, "checkpoints")


def clean_text(value, label, limit=MAX_QUESTION):
    value = " ".join(value.split())
    if not value:
        raise memory.AppError(f"{label} must not be empty.")
    if len(value) > limit:
        raise memory.AppError(f"{label} is longer than {limit} characters.")
    return value


def cmd_load(args):
    for base, path in SOURCES.items():
        name = tenancy.dataset(base, args.tenant)
        memory.forget(name)
        memory.remember((memory.ROOT / path).read_text(encoding="utf-8"), name)
        print(f"loaded {path} into dataset '{name}'")
    checkpoints = sorted((memory.ROOT / "data").glob("checkpoint_*.md"))
    checkpoint_set = tenancy.dataset("checkpoints", args.tenant)
    if checkpoints:
        memory.forget(checkpoint_set)
    for path in checkpoints:
        memory.remember(path.read_text(encoding="utf-8"), checkpoint_set)
        print(f"loaded {path.relative_to(memory.ROOT)} into dataset '{checkpoint_set}'")


def cmd_ask(args):
    question = clean_text(" ".join(args.question), "Question")
    for result in memory.recall(question, tenancy.datasets(ASK_DATASETS, args.tenant)):
        print(f"[dataset: {result['dataset']}] {result['text']}\n")


def cmd_propose(args):
    part = parts.load_part(args.part_id)
    target = part["cost_target_pct"]
    print(f"{part['part_id']}: {parts.summary(part)}")
    print(f"Cost target: minus {target}%. {rules.TOY_NOTE}")
    if args.no_memory:
        if args.open_ecr:
            raise memory.AppError("--open-ecr needs a proposal with memory.")
        chosen, total = rules.pick(rules.by_saving(rules.candidates_for(part)), target)
        print("\nProposal WITHOUT memory (ranked by toy saving only):")
        for candidate in chosen:
            print(f"  {candidate.id}: minus {candidate.saving_pct}% (toy)")
        print(f"Total: minus {total}% (toy), target {'met' if total >= target else 'NOT met'}")
        return
    proposal = make_proposal(part, args.strategy, args.tenant)
    print_proposal(proposal)
    path = save_proposal(proposal, args.tenant)
    print(f"\nSaved {path.relative_to(memory.ROOT)}")
    if args.open_ecr:
        print(ecr.open_change_request(proposal))


def make_proposal(part, strategy=proposer.DEFAULT_STRATEGY, tenant=tenancy.DEFAULT):
    notes = []
    results = proposer.assess(part, strategy=strategy, tenant=tenant, notes=notes)
    return {**proposer.build_proposal(part, results), "reviewer_notes": notes}


def print_proposal(proposal):
    print("\nVerdicts from memory:")
    for r in proposal["verdicts"]:
        print(f"\n  {r['candidate']} (minus {r['saving_pct_toy']}% toy): {r['verdict'].upper()}")
        print(f"    reason:  {r['reason']}")
        print(f"    sources: {', '.join(r['sources']) or 'none'}")
        for snippet in r["snippets"]:
            print(f"    recalled [{snippet['dataset']}]: {snippet['text']}")
    if proposal.get("reviewer_notes"):
        print("\nReviewer notes recalled from memory:")
        for note in proposal["reviewer_notes"]:
            print(f"  {note}")
    print("\nProposal:")
    for change in proposal["changes"]:
        review = "  (needs engineer review)" if change["needs_engineer_review"] else ""
        print(f"  {change['candidate']}: minus {change['saving_pct_toy']}% (toy){review}")
    if not proposal["changes"]:
        print("  no change can be proposed, needs engineer review")
    met = "met" if proposal["target_met"] else "NOT met"
    print(f"Total: minus {proposal['total_saving_pct_toy']}% (toy), target {met}")


def proposal_path(part_id, tenant=tenancy.DEFAULT):
    return memory.ROOT / "out" / tenancy.dataset(f"proposal_{part_id}.json", tenant)


def save_proposal(proposal, tenant=tenancy.DEFAULT):
    path = proposal_path(proposal["part_id"], tenant)
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(proposal, indent=2), encoding="utf-8")
    return path


def cmd_feedback(args):
    name = tenancy.dataset(feedback.DATASET, args.tenant)
    note = feedback.add(args.part_id, args.change, args.decision, " ".join(args.reason), name)
    print(f"remembered in dataset '{name}':\n{note}")


def cmd_reset_feedback(args):
    removed = feedback.reset(tenancy.dataset(feedback.DATASET, args.tenant))
    print("feedback memory removed" if removed else "no feedback memory to remove")


def cmd_review(args):
    part_id = parts.load_part(args.part_id)["part_id"]
    findings = reviewer.review(part_id, proposal_path(part_id, args.tenant), args.tenant)
    for f in findings:
        print(f"{f['candidate']}: {f['status'].upper()} - {f['note']}")
    print(f"written to dataset '{tenancy.dataset(reviewer.DATASET, args.tenant)}'")


def build_parser():
    parser = argparse.ArgumentParser(prog="app.py", description=__doc__)
    parser.add_argument("--tenant", default=tenancy.DEFAULT, help="dataset-level scope (default: plain names)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("load", help="load sample data into Cognee").set_defaults(func=cmd_load)
    ask = sub.add_parser("ask", help="ask the memory a question")
    ask.add_argument("question", nargs="+")
    ask.set_defaults(func=cmd_ask)
    propose = sub.add_parser("propose", help="propose design changes for a part")
    propose.add_argument("part_id")
    propose.add_argument("--no-memory", action="store_true", help="baseline without Cognee")
    propose.add_argument("--strategy", choices=["a", "b"], default=proposer.DEFAULT_STRATEGY)
    propose.add_argument("--open-ecr", action="store_true", help="open a draft change request on GitHub")
    propose.set_defaults(func=cmd_propose)
    fb = sub.add_parser("feedback", help="store an engineer decision in memory")
    fb.add_argument("part_id")
    fb.add_argument("change", choices=list(rules.BY_ID))
    fb.add_argument("decision", choices=list(feedback.DECISIONS))
    fb.add_argument("reason", nargs="+")
    fb.set_defaults(func=cmd_feedback)
    sub.add_parser("reset-feedback", help="forget all engineer feedback").set_defaults(func=cmd_reset_feedback)
    review = sub.add_parser("review", help="reviewer agent checks the saved proposal")
    review.add_argument("part_id")
    review.set_defaults(func=cmd_review)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        tenancy.validate(args.tenant)
        args.func(args)
    except memory.AppError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    except Exception as error:  # no raw tracebacks for the user
        print(f"Error: {type(error).__name__}: {str(error)[:300]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
