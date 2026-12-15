import ecr
import memory

PROPOSAL = {
    "part_id": "BR-207", "cost_target_pct": 15, "total_saving_pct_toy": 11, "target_met": False, "note": "toy",
    "changes": [{"candidate": "gusset_to_bent_flange", "saving_pct_toy": 11, "needs_engineer_review": False}],
    "verdicts": [{"candidate": "thickness_3_to_2", "verdict": "blocked", "reason": "ping @someone",
                  "sources": ["ECR-0412"]}],
}


def test_body_lists_blocked_with_sources_and_no_mentions():
    body = ecr.build_body(PROPOSAL)
    assert "thickness_3_to_2: blocked" in body and "ECR-0412" in body and "@" not in body


def test_fallback_file_when_gh_missing(monkeypatch, tmp_path):
    def missing(*args, **kwargs):
        raise FileNotFoundError("gh")

    monkeypatch.setattr(ecr.subprocess, "run", missing)
    monkeypatch.setattr(memory, "ROOT", tmp_path)
    assert "ECR_DRAFT_BR-207.md" in ecr.open_change_request(PROPOSAL)
    assert (tmp_path / "out" / "ECR_DRAFT_BR-207.md").is_file()
