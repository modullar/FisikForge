import json

import pytest

import parts
import rules
import verdicts

IDS = ["laser_to_punching"]
GOOD = json.dumps({"verdicts": [{"candidate": IDS[0], "verdict": "supported", "reason": "ok", "sources": ["ECR-0460"]}]})


def judge(llm):
    part = parts.load_part("BR-207")
    return verdicts.judge(parts.summary(part), [rules.BY_ID[IDS[0]]], [], llm=llm)[IDS[0]]


def test_parse_good():
    assert verdicts.parse_verdicts(GOOD, IDS)[IDS[0]]["verdict"] == "supported"


@pytest.mark.parametrize("raw", [
    "", "not json", "[]", '{"verdicts": 3}', '{"verdicts": []}', None,
    json.dumps({"verdicts": [{"candidate": IDS[0], "verdict": "maybe", "reason": "x", "sources": []}]}),
])
def test_parse_malformed(raw):
    with pytest.raises(ValueError):
        verdicts.parse_verdicts(raw, IDS)


def test_retry_once_then_succeed():
    answers = iter(["garbage", GOOD])
    assert judge(lambda prompt: next(answers))["verdict"] == "supported"


def test_two_failures_give_unknown():
    calls = []
    result = judge(lambda prompt: calls.append(1) or "garbage")
    assert len(calls) == 2
    assert result["verdict"] == "unknown" and "engineer review" in result["reason"]
