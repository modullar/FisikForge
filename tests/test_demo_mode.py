from pathlib import Path

from streamlit.testing.v1 import AppTest

UI = str(Path(__file__).resolve().parent.parent / "ui.py")


def test_demo_is_open_and_offers_no_writes(monkeypatch):
    monkeypatch.setenv("DM_DEMO", "1")
    at = AppTest.from_file(UI, default_timeout=60).run()
    assert not at.text_input
    assert [b.label for b in at.button] == ["Propose"]
    assert len(at.get("plotly_chart")) == 1  # the part is shown before anything is proposed
