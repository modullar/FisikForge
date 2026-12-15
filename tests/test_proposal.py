import parts
import proposer
import rules


def results(**verdict_by_id):
    return [{"candidate": i, "verdict": v, "saving_pct_toy": rules.BY_ID[i].saving_pct}
            for i, v in verdict_by_id.items()]


def test_supported_first_and_blocked_never():
    part = parts.load_part("BR-207")
    proposal = proposer.build_proposal(part, results(
        thickness_3_to_2="blocked", gusset_to_bent_flange="supported", laser_to_punching="supported",
        **{"material_1.4404_to_1.4301": "no_precedent", "flatness_0.2_to_0.5": "unknown"}))
    assert [c["candidate"] for c in proposal["changes"]] == ["gusset_to_bent_flange", "laser_to_punching"]
    assert proposal["total_saving_pct_toy"] == 15 and proposal["target_met"]


def test_no_precedent_marked_for_review():
    proposal = proposer.build_proposal(parts.load_part("BR-207"), results(
        thickness_3_to_2="no_precedent", gusset_to_bent_flange="supported"))
    assert proposal["changes"][1]["needs_engineer_review"] is True


def test_snippets_return_raw_source_lines():
    context = ("The question is: flange?\n__node_content_start__\nECR-0412, 2026-03-04. Decision: REJECTED.\n"
               "__node_content_end__\nECR-0412 -- derived -- edge")
    found = proposer.snippets([{"dataset": "ecr", "text": context}], ["ECR-0412"])
    assert found == [{"dataset": "ecr", "text": "ECR-0412, 2026-03-04. Decision: REJECTED."}]
