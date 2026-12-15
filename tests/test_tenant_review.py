import json

import pytest

import memory
import parts
import proposer
import reviewer
import tenancy


def test_dataset_names():
    assert tenancy.dataset("ecr") == "ecr"
    assert tenancy.dataset("ecr", "other") == "other__ecr"
    for bad in ("", "A", "a__b", "../x"):
        with pytest.raises(memory.AppError):
            tenancy.validate(bad)


def nothing_stored(*args, **kwargs):
    raise memory.MemoryNotLoaded("empty")


def test_other_tenant_finds_no_precedents():
    results = proposer.assess(parts.load_part("BR-207"), tenant="other", recall=nothing_stored, llm=None)
    assert {r["verdict"] for r in results} == {"no_precedent"}


def test_default_tenant_needs_loaded_memory():
    with pytest.raises(memory.MemoryNotLoaded):
        proposer.assess(parts.load_part("BR-207"), recall=nothing_stored)


def test_reviewer_findings_parse_and_fail_closed():
    good = json.dumps({"findings": [{"candidate": "x", "status": "pass", "note": "ok"}]})
    assert reviewer.parse_findings(good, ["x"])[0]["status"] == "pass"
    for bad in ("", "{}", '{"findings": [1]}'):
        with pytest.raises(ValueError):
            reviewer.parse_findings(bad, ["x"])
    found = reviewer.check(parts.load_part("BR-207"), ["laser_to_punching"], [], lambda p: "junk")
    assert found[0]["status"] == "unknown"
