"""Draft engineering change request: a GitHub issue, or a local file if gh fails."""
import subprocess

import memory


def build_body(proposal):
    lines = [
        f"Draft change request for part {proposal['part_id']}. Sample data is invented.",
        proposal["note"],
        "",
        f"Cost target: minus {proposal['cost_target_pct']}%. Proposed: minus {proposal['total_saving_pct_toy']}% "
        f"(toy), target {'met' if proposal['target_met'] else 'NOT met'}.",
        "",
        "## Proposed changes",
    ]
    for change in proposal["changes"]:
        review = " (needs engineer review)" if change["needs_engineer_review"] else ""
        lines.append(f"- {change['candidate']}: minus {change['saving_pct_toy']}% (toy){review}")
    if not proposal["changes"]:
        lines.append("- none, needs engineer review")
    for title, wanted in (("Blocked options", "blocked"), ("All other verdicts", None)):
        lines += ["", f"## {title}"]
        picked = [r for r in proposal["verdicts"] if (r["verdict"] == "blocked") == (wanted == "blocked")]
        for r in picked:
            sources = ", ".join(r["sources"]) or "none"
            lines.append(f"- {r['candidate']}: {r['verdict']}. {r['reason']} Sources: {sources}")
        if not picked:
            lines.append("- none")
    # Stop memory text from notifying GitHub users.
    return "\n".join(lines).replace("@", "(at)") + "\n"


def open_change_request(proposal):
    """Return a message saying where the request went."""
    title = f"Draft ECR: cost reduction for {proposal['part_id']}"
    body = build_body(proposal)
    try:
        done = subprocess.run(
            ["gh", "issue", "create", "--title", title, "--body-file", "-"],
            input=body, capture_output=True, text=True, timeout=60, cwd=memory.ROOT, check=True,
        )
        return f"GitHub issue created: {done.stdout.strip()}"
    except (OSError, subprocess.SubprocessError) as error:
        path = memory.ROOT / "out" / f"ECR_DRAFT_{proposal['part_id']}.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"# {title}\n\n{body}", encoding="utf-8")
        return f"gh is missing or failed ({type(error).__name__}). Wrote {path.relative_to(memory.ROOT)} instead."
