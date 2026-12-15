import datetime

import pytest

import app
import feedback
import memory

MATERIAL = "material_1.4404_to_1.4301"


def test_note_holds_all_fields():
    note = feedback.build_note("BR-207", MATERIAL, "reject", "Customer spec requires 1.4404",
                               today=datetime.date(2026, 12, 15))
    for piece in ("2026-12-15", "BR-207", "washdown", MATERIAL, "REJECTED", "Customer spec"):
        assert piece in note


@pytest.mark.parametrize("args", [
    ("BR-1", MATERIAL, "reject", "x"),
    ("BR-207", "nope", "reject", "x"),
    ("BR-207", MATERIAL, "maybe", "x"),
    ("BR-207", MATERIAL, "reject", "   "),
    ("BR-207", MATERIAL, "reject", "x" * 501),
])
def test_bad_feedback_rejected(args):
    with pytest.raises(memory.AppError):
        feedback.build_note(*args)


def test_bad_question_rejected():
    with pytest.raises(memory.AppError):
        app.clean_text("  ", "Question")
    with pytest.raises(memory.AppError):
        app.clean_text("x" * 501, "Question")


def test_cli_shows_clean_error(capsys):
    assert app.main(["propose", "../x", "--no-memory"]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("Error:") and "Traceback" not in captured.err
