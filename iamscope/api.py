"""Offline scenario workbench for development."""

from fastapi import FastAPI

from iamscope.model import Comparison, Evaluation
from iamscope.workbench import analyze, compare

app = FastAPI(title="IAMScope")


@app.post("/evaluate")
def evaluate_request(input: Evaluation) -> dict:
    return analyze(input)


@app.post("/compare")
def compare_policies(input: Comparison) -> dict:
    return compare(input)
