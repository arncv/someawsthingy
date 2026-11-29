import json
from pathlib import Path

import pytest

from iamscope.evaluator import evaluate
from iamscope.model import Comparison, Evaluation

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
FILES = sorted(FIXTURES.glob("*.json"))


def payload(name):
    return json.loads((FIXTURES / f"{name}.json").read_text())["input"]


def request_case(case, version="after", request=1):
    return Evaluation.model_validate({
        "schema_version": case["schema_version"], "account": case["account"], "bucket": case["bucket"],
        "policies": case[version], "request": case["requests"][request],
    })


@pytest.mark.parametrize("file", FILES, ids=[file.stem for file in FILES])
def test_case_decisions(file):
    data = json.loads(file.read_text())
    Comparison.model_validate(data["input"])
    for version in ("before", "after"):
        actual = [
            evaluate(request_case(data["input"], version, index)).decision
            for index, _ in enumerate(data["input"]["requests"])
        ]
        assert actual == data["expected"][version]


def test_deny_precedence_is_independent_of_statement_order():
    case = payload("explicit-denial")
    for _ in range(2):
        result = evaluate(request_case(case))
        assert result.rule == "matching_deny"
        assert {item.effect for item in result.matches} == {"Allow", "Deny"}
        case["after"]["identity"][0]["Statement"].reverse()


def test_direct_grant_is_overridden_by_explicit_boundary_deny():
    case = payload("direct-user-grant")
    deny = dict(case["before"]["bucket"]["Statement"][0], Effect="Deny")
    del deny["Principal"]
    case["before"]["boundary"]["Statement"].append(deny)
    assert evaluate(request_case(case, "before")).decision == "explicit_deny"


def test_boundary_alone_cannot_grant():
    case = payload("permissions-boundary")
    case["after"]["identity"] = []
    assert evaluate(request_case(case, request=0)).rule == "missing_grant"


def test_wrong_principal_does_not_match_bucket_grant():
    case = payload("direct-user-grant")
    case["requests"][1]["principal"] += "-other"
    assert evaluate(request_case(case, "before")).decision == "implicit_deny"


def test_unrelated_key_does_not_match_narrow_grant():
    case = payload("least-privilege")
    case["requests"][0]["resource"] = case["requests"][0]["resource"].replace("/reports/", "/Reports/")
    assert evaluate(request_case(case, request=0)).decision == "implicit_deny"


@pytest.mark.parametrize("field,value", [("Condition", {}), ("NotAction", "s3:PutObject")])
def test_unsupported_statements_are_not_ignored(field, value):
    case = payload("explicit-denial")
    case["after"]["identity"][0]["Statement"][1][field] = value
    result = evaluate(request_case(case, request=0))
    assert result.decision == "unsupported"
    assert field in result.issues[0]
    assert result.matches == []


@pytest.mark.parametrize("principal", [
    "arn:aws:iam::222233334444:user/reporting",
    "arn:aws:sts::111122223333:assumed-role/reporting/session",
])
def test_unsupported_principal(principal):
    case = payload("least-privilege")
    case["requests"][1]["principal"] = principal
    assert evaluate(request_case(case)).decision == "unsupported"
