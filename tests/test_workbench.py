from fastapi.testclient import TestClient

from iamscope.api import app
from iamscope.export import catalog
from test_evaluator import FIXTURES

client = TestClient(app)


def test_api_matches_export_and_graph_references_evidence():
    for case in catalog(FIXTURES)["cases"]:
        payload = case["input"]
        compare = client.post("/compare", json=payload)
        assert compare.status_code == 200
        assert compare.json() == case["result"]

        for row in compare.json()["requests"]:
            for version in ("before", "after"):
                request = {key: payload[key] for key in ("schema_version", "account", "bucket")}
                request.update(request=row["request"], policies=payload[version])
                result = client.post("/evaluate", json=request).json()
                assert result == row[version]
                refs = {match["ref"] for match in result["matches"]}
                assert {edge["evidence"] for edge in result["graph"]["edges"]} == refs


def test_malformed_input_is_distinct_from_a_decision():
    assert client.post("/evaluate", json={}).status_code == 422
