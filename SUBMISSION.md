# Design Memory, by LoopForgeLab

Track 7, Open Innovation.

Live demo: https://design-memory-production.up.railway.app (password given to judges separately).
The web page also shows a schematic 3D view of the bracket before and after the proposed change (`de20db9`).
It is drawn from the part description, not from CAD.

## Problem

A design agent repeats cost-saving changes that were already rejected on a sibling part, because the reason
sits in a change-request note or a supplier email. This is a hypothesis from customer interviews; time saved
is not measured.

## Data sources and Cognee datasets (all sample data is invented)

- `data/ecr_log.md`, engineering change log of bracket BR-114: dataset `ecr`.
- `data/supplier_feedback.md`, supplier email with press brake, welding and batch limits: dataset `supplier`.
- Engineer decisions typed in the CLI or UI: dataset `feedback`.
- Reviewer agent findings: dataset `reviews`.
- `data/checkpoint_01M9XXG0MFW291JKEXXDRXRCEG.md`, excerpt of an Entire checkpoint: dataset `checkpoints`.

## How the agent uses memory at runtime

One recall per part over `ecr`, `supplier`, `feedback` and `reviews`, then one LLM call returns a verdict per
candidate change (blocked, supported, no_precedent) with sources. Supported changes are used first,
no_precedent ones are marked for engineer review, blocked ones never enter the proposal.

On BR-207 (cost target minus 15%, toy values):

| | Proposal |
|---|---|
| Without memory | thickness 3 to 2 mm, 18%: the change rejected in ECR-0412 |
| With memory | bent flange plus punching, 15%; thickness (ECR-0412) and flatness (ECR-0447) blocked |

On BR-310, the material change was `no_precedent` until an engineer rejected it on BR-207; in a new process it
then showed `blocked`, citing the engineer note.

## How Entire was used

Each step was committed with its AI session captured as a checkpoint and pushed. The step 4 checkpoint,
`01M9XXG0MFW291JKEXXDRXRCEG`, records the choice between two query strategies. Eval on BR-207, from
[DECISIONS.md](DECISIONS.md):

| Strategy | Scores, 3 runs | Seconds per run |
|---|---|---|
| A, one recall per part | 5/5, 5/5, 5/5 | 14.2, 4.3, 5.6 |
| B, one recall per candidate | 5/5, 5/5, 5/5 | 24.4, 14.9, 13.5 |

An excerpt of that checkpoint is loaded into Cognee, so the app can answer why it queries memory this way and
name the checkpoint.

## Checkpoint highlight

> **ID:** `01M9XXG0MFW291JKEXXDRXRCEG`
> **What we tried:** one broad recall per part against one recall per candidate change.
> **What we learned:** both scored 5/5 on every run; B was slower and made more calls. The sample memory is too
> small to tell them apart on accuracy.
> **What changed:** strategy A stayed the default.
> **See it:** `entire checkpoint explain 01M9XXG0MFW291JKEXXDRXRCEG`

## Bonus criteria

- Step 7, change request as GitHub issue: implemented, `c079cc0` ([issue 1](https://github.com/modullar/FisikForge/issues/1)).
- Step 8, Streamlit UI with Cognee's graph export: implemented, `7515366`.
- Step 9, Snyk scan and fixes: not implemented.
- Step 10, ontology grounding: implemented, `0168c1b`.
- Step 11, reviewer agent and dataset-level tenant scoping: implemented, `8a26c9d`.
- Step 12, improve from rated answers: not implemented; tried and reverted, `700f00a`.
- Step 13, Entire trail finding fixed: not implemented.
- Step 14, Cognee MCP backend: not implemented.

## Not implemented

- Step 9: skipped by the team. No Snyk, pip-audit or bandit scan was run.
- Step 12: ratings ran through `cognee.improve`, but the BR-207 eval then fell from 5/5 to 4/5, see DECISIONS.md.
- Step 13: `entire trail create` answered that trails are not enabled for this repository.
- Step 14: Docker was not running (`docker info` failed).
