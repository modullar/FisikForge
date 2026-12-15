Entire checkpoint 01M9XXG0MFW291JKEXXDRXRCEG (commit f93ac58, step 4: strategy B, one recall per candidate, eval decides)
This checkpoint records why the agent queries memory the way it does (strategy A versus strategy B).

## Files (5)

- `DECISIONS.md`
- `app.py`
- `eval/strategy_b.txt`
- `proposer.py`
- `tests/test_proposal.py`

── Transcript (checkpoint scope) ───────────────────────────
[Assistant] Strategy A scored 5/5 on all three runs. Step 4: strategy B, the full `propose` command and the decision.

[Tool] Bash: Add strategy B and propose output, run eval

[Assistant] Both strategies scored 5/5 on every run, so A stays the default. B was slower and took more calls.

[Tool] Bash: Write decision record and run memory proposal

[Assistant] The proposal is right (bent flange plus punching, 15%), but the snippets include Cognee's query header and derived sentences. Tightening them to the raw source lines before committing.

[Tool] Bash: Fix snippets, rerun check, commit step 4
