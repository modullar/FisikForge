from pathlib import Path

from streamlit.testing.v1 import AppTest

import feedback
import parts
import proposer
import rules

UI = str(Path(__file__).resolve().parent.parent / "ui.py")


def test_demo_is_open_and_offers_no_writes(monkeypatch):
    monkeypatch.setenv("DM_DEMO", "1")
    at = AppTest.from_file(UI, default_timeout=60).run()
    assert [t.label for t in at.text_input] == ["Your question"]  # no password field
    labels = [b.label for b in at.button]
    assert labels[:2] == ["▶ Start demo (clears saved decisions)", "2. Suggest cost savings"]
    assert "Open change request" not in labels and "Remember" not in labels
    assert "What is the minimum flange length?" in labels
    assert len(at.get("plotly_chart")) == 1  # the part is shown before anything is proposed


def test_accept_and_reject_each_change(monkeypatch):
    monkeypatch.setenv("DM_DEMO", "1")
    part = parts.load_part("BR-207")
    results = [{"candidate": c.id, "saving_pct_toy": c.saving_pct, "reason": "r", "sources": [], "snippets": [],
                "verdict": "supported" if c.id in ("gusset_to_bent_flange", "laser_to_punching") else "blocked"}
               for c in rules.candidates_for(part)]
    at = AppTest.from_file(UI, default_timeout=60)
    at.session_state["answer"] = proposer.build_proposal(part, results)
    at.run()
    at.button(key="accept-gusset_to_bent_flange").click().run()
    assert any(s.value == "Accepted" for s in at.success)
    assert len(at.get("plotly_chart")) == 3  # today, with memory, without
    assert any("repeats a ruled-out change" in e.value for e in at.error)
    at.button(key="reject-laser_to_punching").click().run()  # no reason given
    assert at.warning and at.button(key="reject-laser_to_punching")
    at.text_input(key="why-laser_to_punching").input("tooling too expensive")
    at.button(key="reject-laser_to_punching").click().run()
    assert any("Saves 11%" in w.value for w in at.warning)
    assert any("Rejected by you: tooling too expensive" in t.value for t in at.text)
    assert not at.exception


def test_start_demo_forgets_saved_decisions(monkeypatch):
    calls = []
    monkeypatch.delenv("DM_DEMO", raising=False)
    monkeypatch.setattr(feedback, "reset", lambda: calls.append(1))
    at = AppTest.from_file(UI, default_timeout=60).run()
    at.session_state["decisions-BR-207"] = {"laser_to_punching": ("reject", "x")}
    at.button[0].click().run()
    assert calls == [1] and "decisions-BR-207" not in at.session_state
