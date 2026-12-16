# FisikForge, by LoopForgeLab

Track 7, Open Innovation

Repo: https://github.com/modullar/FisikForge

Demo: https://design-memory-production.up.railway.app (open to everyone, no password). It is a restricted
build: feedback and change requests are turned off, and memory is rebuilt at each restart.
It runs from the `Dockerfile` with `LLM_API_KEY` set as a server variable. Each part's proposal is reused for an hour.

## Problem

A design agent must decrease the cost of a machine part. It selects the design change with the largest saving. But engineers tested that design change before on a similar part, and they rejected it. The reason is in a change request or in an email from the supplier. The agent cannot see it, so it recommends the same design change again. This is a hypothesis from customer interviews by LoopForgeLab. We did not measure the lost time.

## What FisikForge does

The user gives a part and a cost target. The agent lists possible design changes. It searches its memory for each design change. It removes each design change that engineers rejected before. It recommends the other design changes and shows its sources. When the engineer rejects a recommendation and gives a reason, the agent stores the reason and uses it for the next part.

## Data sources and Cognee datasets

We invented all sample data.

- `ecr`: `data/ecr_log.md`, four change requests for bracket BR-114
- `supplier`: `data/supplier_feedback.md`, one supplier email with process limits and a quote
- `feedback`: decisions that the engineer gives during use
- `checkpoints`: `data/checkpoint_01M9XXG0MFW291JKEXXDRXRCEG.md`, our Entire decision checkpoint

## How the agent uses memory at runtime

The agent calls `cognee.recall` while it runs, one time for each part. Without memory, the agent recommends thinner steel for bracket BR-207. Engineers rejected thinner steel before on bracket BR-114, because the weld heat deformed the bracket. With memory, after a restart, the agent recommends a bent bracket with no weld. It cites change request ECR-0431 and the supplier quote. If you remove Cognee, the agent recommends the rejected design change again.

## How we used Entire

We built FisikForge with Claude Code in tracked sessions, with one commit for each step. Decision checkpoint: `01M9XXG0MFW291JKEXXDRXRCEG`. We tested two methods to search memory on the same five test cases. The first method (one search for each part) got 5 of 5 correct answers. The second method (one search for each design change) got 5 of 5. We kept the first method because it was faster and made fewer calls. To verify, run: `entire checkpoint explain 01M9XXG0MFW291JKEXXDRXRCEG`

## Bonus criteria

- The app explains its own development. Checkpoint `01M9XXG0MFW291JKEXXDRXRCEG` is in Cognee, and the app answers why it searches memory this way.
- Memory that learns. Feedback from the engineer changes the next recommendation after a restart.
- Agent actions. The agent opens a GitHub issue with the recommendation.
- Visible memory. Each verdict shows the recalled text and its dataset.

## Setup

Python 3.10 or newer (built with 3.12).

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
# create .env with one line: LLM_API_KEY=<your OpenAI-compatible key>
.venv/bin/python scripts/env_check.py
.venv/bin/python app.py load          # about 2 minutes
```

Optional environment variables: `DM_VERDICT_MODEL` (default: Cognee's model), `DM_RECALL_TIMEOUT` (seconds, default 90).

## Commands

Run with `.venv/bin/python`.

| Command | What it does |
|---|---|
| `app.py load` | loads the change log, supplier email and checkpoint excerpt into their own datasets |
| `app.py ask "<question>"` | recalls and prints each answer with its source dataset |
| `app.py propose BR-207 --no-memory` | baseline: ranks by toy saving only |
| `app.py propose BR-207` | verdict per change with sources and recalled text; writes `out/proposal_BR-207.json` |
| `app.py propose BR-207 --strategy b` | one recall per candidate instead of one per part |
| `app.py propose BR-207 --open-ecr` | also opens a draft change request as a GitHub issue (needs `gh`) |
| `app.py feedback BR-207 <change> reject "<reason>"` | stores an engineer decision in memory (`accept` or `reject`) |
| `app.py reset-feedback` | forgets all engineer feedback |
| `app.py review BR-207` | reviewer agent checks the saved proposal against supplier limits |
| `app.py --tenant other propose BR-207` | same, scoped to another tenant's datasets |
| `eval_recall.py --strategy a` | scores BR-207 verdicts over 3 runs, saves to `eval/` |
| `scripts/restart_proof.sh` | load, then ask in a new process |
| `scripts/check_ontology.py` | lists graph nodes grounded in the ontology |
| `scripts/demo.sh` | the demo, see [DEMO.md](DEMO.md) |
| `.venv/bin/streamlit run ui.py` | web page on localhost |
| web page, "3D view of the change" | schematic before and after bracket, not CAD |
| `.venv/bin/pytest -q` | tests, no network needed |

Change ids: `thickness_3_to_2`, `gusset_to_bent_flange`, `material_1.4404_to_1.4301`, `flatness_0.2_to_0.5`, `laser_to_punching`.

Tenants use **dataset-level scoping**: the default tenant uses plain dataset names, any other tenant uses
`<tenant>__<name>` and recalls only those. It is not access control.

## Architecture

1. `data/`, `parts/`: invented change log, supplier email and part descriptions.
2. `memory.py`: the only Cognee layer (remember, recall, forget, graph export), with timeouts.
3. `ontology/design_memory.owl`: classes and relations that ground the graph.
4. `rules.py`: candidate changes with toy cost deltas.
5. `proposer.py`: one recall per part, then verdicts; supported first, blocked never.
6. `verdicts.py`: one LLM call returning JSON, one retry, then "unknown, needs engineer review".
7. `feedback.py`: engineer decisions become memory in dataset `feedback`.
8. `reviewer.py`: second agent, writes findings to dataset `reviews` that the proposer recalls.
9. `ecr.py`: draft change request as a GitHub issue, or a local file.
10. `app.py` (CLI) and `ui.py` (Streamlit) call the same functions.

## Limits

- The cost values are not real. The agent reads part descriptions and cannot read CAD geometry.
- The sample memory is a few short documents and the eval covers one part (BR-207). It says nothing about
  accuracy on a real change log.
- Verdicts come from an LLM and can be wrong. An engineer must approve every change.
- Cognee's graph database is locked by one process: stop the UI before using the CLI.
- Reviewer notes accumulate in `reviews`; there is no command to clear them.
- Learning from rated answers is not included, see [DECISIONS.md](DECISIONS.md).
