# Decisions

## How the agent queries memory: strategy A or B

- **Strategy A:** one broad recall per part, then one verdict call for all candidates.
- **Strategy B:** one recall per candidate change, then one verdict call per candidate.

Eval: `eval_recall.py`, five expected verdicts for BR-207, three runs each, datasets `ecr` and `supplier`.

| Strategy | Run 1 | Run 2 | Run 3 | Mean | Seconds per run | Recall + verdict calls per part |
|---|---|---|---|---|---|---|
| A | 5/5 | 5/5 | 5/5 | 5.00 | 14.2, 4.3, 5.6 | 1 + 1 |
| B | 5/5 | 5/5 | 5/5 | 5.00 | 24.4, 14.9, 13.5 | 5 + 5 |

**Default: A.** It scores the same as B, is faster and makes fewer calls.

**What this eval does not show:** the sample memory is two short documents, so either strategy recalls
nearly all of it. The tie says nothing about which would be more accurate on a large change log.
Re-run the eval with `--strategy b` when the memory grows. Full tables: `eval/strategy_a.txt`, `eval/strategy_b.txt`.
