"""Score the verdicts for BR-207 against expected ones."""
import argparse
import sys
import time

import memory
import parts
import proposer

EXPECTED = {
    "thickness_3_to_2": "blocked",
    "gusset_to_bent_flange": "supported",
    "material_1.4404_to_1.4301": "no_precedent",
    "flatness_0.2_to_0.5": "blocked",
    "laser_to_punching": "supported",
}
BASE_DATASETS = ("ecr", "supplier")  # feedback and reviews would change the expected answers
RUN_LIMIT_S = 180


def evaluate(strategy, runs=3):
    part = parts.load_part("BR-207")
    rows, note = [], ""
    for number in range(1, runs + 1):
        started = time.time()
        results = proposer.assess(part, datasets=BASE_DATASETS, strategy=strategy)
        seconds = time.time() - started
        rows.append(({r["candidate"]: r["verdict"] for r in results}, seconds))
        if seconds > RUN_LIMIT_S and number == 1:
            note = "First run took over 3 minutes, so only 1 run was done."
            break
    return rows, note


def table(strategy, rows, note):
    header = f"{'candidate':28} {'expected':13}" + "".join(f"run {i + 1:<10}" for i in range(len(rows)))
    lines = [f"Strategy {strategy.upper()} on BR-207", header]
    for candidate, expected in EXPECTED.items():
        lines.append(f"{candidate:28} {expected:13}" + "".join(f"{r[candidate]:14}" for r, _ in rows))
    scores = [sum(r[c] == e for c, e in EXPECTED.items()) for r, _ in rows]
    lines.append(f"{'score (of 5)':42}" + "".join(f"{s:<14}" for s in scores))
    lines.append(f"{'seconds':42}" + "".join(f"{t:<14.1f}" for _, t in rows))
    lines.append(f"mean score: {sum(scores) / len(scores):.2f}")
    if note:
        lines.append(note)
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strategy", choices=["a", "b"], default=proposer.DEFAULT_STRATEGY)
    parser.add_argument("--runs", type=int, choices=range(1, 4), default=3)
    args = parser.parse_args(argv)
    try:
        output = table(args.strategy, *evaluate(args.strategy, args.runs))
    except memory.AppError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except Exception as error:
        print(f"Error: {type(error).__name__}: {str(error)[:300]}", file=sys.stderr)
        return 1
    folder = memory.ROOT / "eval"
    folder.mkdir(exist_ok=True)
    (folder / f"strategy_{args.strategy}.txt").write_text(output, encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
