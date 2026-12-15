from pathlib import Path

from streamlit.testing.v1 import AppTest

UI = str(Path(__file__).resolve().parent.parent / "ui.py")


def page(monkeypatch, password):
    monkeypatch.setenv("DM_DEMO", "1")
    monkeypatch.setenv("DM_PASSWORD", password)
    return AppTest.from_file(UI, default_timeout=60).run()


def test_demo_needs_configured_password(monkeypatch):
    at = page(monkeypatch, "")
    assert at.error and not at.button and not at.selectbox


def test_demo_hides_writes_after_sign_in(monkeypatch):
    at = page(monkeypatch, "test-only-value")
    assert not at.selectbox
    at.text_input[0].input("wrong").run()
    assert not at.selectbox
    at.text_input[0].input("test-only-value").run()
    assert [b.label for b in at.button] == ["Propose"]
    assert len(at.get("plotly_chart")) == 1  # the part is shown before anything is proposed
