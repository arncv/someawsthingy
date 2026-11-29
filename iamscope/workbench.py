"""Shared API and static export responses."""

import networkx as nx

from iamscope.evaluator import evaluate
from iamscope.model import Comparison, Evaluation, Result


def permission_graph(input: Evaluation, result: Result) -> dict:
    graph = nx.DiGraph()
    graph.add_node("principal", label=input.request.principal)
    graph.add_node("resource", label=input.request.resource)
    for evidence in result.matches:
        sid = evidence.statement.get("Sid") or evidence.ref
        label = "explicitly denies" if evidence.effect == "Deny" else (
            "sets a boundary" if evidence.source == "boundary" else "supplies an allow"
        )
        graph.add_node(evidence.ref, label=sid, evidence=evidence.ref)
        graph.add_edge("principal", evidence.ref, label="matches", evidence=evidence.ref)
        graph.add_edge(evidence.ref, "resource", label=label, evidence=evidence.ref)
    return nx.node_link_data(graph, edges="edges")


def analyze(input: Evaluation) -> dict:
    result = evaluate(input)
    return {**result.model_dump(), "graph": permission_graph(input, result)}


def compare(input: Comparison) -> dict:
    return {
        "schema_version": input.schema_version,
        "requests": [{
            "request": request.model_dump(),
            **{
                version: analyze(Evaluation(
                    schema_version=input.schema_version, account=input.account, bucket=input.bucket,
                    request=request, policies=getattr(input, version),
                ))
                for version in ("before", "after")
            },
        } for request in input.requests],
    }
