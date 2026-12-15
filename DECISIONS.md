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

## Ontology grounding (step 10): kept

After rebuilding the datasets with `ontology/design_memory.owl`, strategy A still scored 5/5 on three runs
(28.6, 5.5 and 6.2 s), and graph nodes carry ontology classes (`scripts/check_ontology.py`: 8 of 20 nodes in
`ecr`, 10 of 33 in `supplier`). `eval/strategy_a.txt` now holds that rerun; the numbers in the table above are
from the step 4 commit. The eval shows no accuracy gain from the ontology, only no loss.

## Step 12, improve from rated answers: tried and reverted

Thumbs up and down called `cognee.session.add_feedback` and `cognee.improve` on the rated session.
It ran and moved graph `feedback_weight` values, but `improve` always runs `persist_session_qa`, which
writes the rated Q&A (liked or not) into the rated dataset. After ratings, the BR-207 eval fell from 5/5
to 4/5 on all three runs: the flatness rejection (ECR-0447) came back as `no_precedent`
(`eval/step12_after_ratings.txt`). We did not isolate whether the written-back Q&A or the ranking weights
caused it. The code was reverted; engineer feedback (step 5) stays the learning loop. After rebuilding
memory the eval was 5/5 again.
