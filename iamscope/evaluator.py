"""Evaluate a single request inside the documented IAMScope subset."""

import re
from collections.abc import Iterator
from typing import Literal

from iamscope.model import Evaluation, Evidence, Result

Source = Literal["identity", "boundary", "bucket"]
FIELDS = {"Sid", "Effect", "Action", "Resource"}


class Unsupported(ValueError):
    """Input requires semantics outside the modeled subset."""


def is_user(value: object, account: str) -> bool:
    return isinstance(value, str) and bool(
        re.fullmatch(rf"arn:aws:iam::{account}:user/[\w+=,.@-]+(?:/[\w+=,.@-]+)*", value, re.ASCII)
    )


def is_object(value: object, bucket: str, *, pattern: bool = False) -> bool:
    prefix = f"arn:aws:s3:::{bucket}/"
    if not isinstance(value, str) or not value.startswith(prefix):
        return False
    key = value[len(prefix):]
    if pattern and key.endswith("*"):
        key = key[:-1]
    elif not key:
        return False
    return not any(token in key for token in ("*", "?", "${"))


def terms(value: object) -> list[str]:
    values = value if isinstance(value, list) else [value]
    if not values or any(not isinstance(item, str) or not item for item in values):
        raise Unsupported("Action and Resource require strings or nonempty lists of strings.")
    return values


def documents(input: Evaluation) -> Iterator[tuple[Source, str, dict]]:
    for index, doc in enumerate(input.policies.identity):
        yield "identity", f"identity[{index}]", doc
    if input.policies.boundary is not None:
        yield "boundary", "boundary", input.policies.boundary
    if input.policies.bucket is not None:
        yield "bucket", "bucket", input.policies.bucket


def statements(doc: dict) -> list[dict]:
    if doc.keys() - {"Version", "Id", "Statement"} or doc.get("Version", "2012-10-17") != "2012-10-17":
        raise Unsupported("Only 2012-10-17 policy documents with optional Id are supported.")
    if "Id" in doc and not isinstance(doc["Id"], str):
        raise Unsupported("Policy Id must be a string.")
    value = doc.get("Statement")
    items = value if isinstance(value, list) else [value]
    if not items or any(not isinstance(item, dict) for item in items):
        raise Unsupported("Statement must be an object or a nonempty list of objects.")
    return items


def matches_statement(input: Evaluation, source: Source, statement: dict) -> bool:
    fields = FIELDS | ({"Principal"} if source == "bucket" else set())
    extra = statement.keys() - fields
    if extra:
        raise Unsupported("Unsupported statement fields: " + ", ".join(sorted(extra)))
    if statement.get("Effect") not in ("Allow", "Deny"):
        raise Unsupported("Effect must be Allow or Deny.")
    if "Sid" in statement and not isinstance(statement["Sid"], str):
        raise Unsupported("Sid must be a string.")
    actions = terms(statement.get("Action"))
    if any(action.lower() != "s3:getobject" for action in actions):
        raise Unsupported("Only the literal s3:GetObject action is modeled.")
    resources = terms(statement.get("Resource"))
    if any(not is_object(resource, input.bucket, pattern=True) for resource in resources):
        raise Unsupported("Resources must be object ARNs in the declared bucket, optionally ending with *.")
    if source == "bucket":
        principal = statement.get("Principal")
        if not isinstance(principal, dict) or principal.keys() != {"AWS"} or not is_user(principal["AWS"], input.account):
            raise Unsupported("Bucket policies require an exact same-account IAM user ARN under Principal.AWS.")
        if principal["AWS"] != input.request.principal:
            return False
    resource = input.request.resource
    return any(resource.startswith(term[:-1]) if term.endswith("*") else resource == term for term in resources)


def evaluate(input: Evaluation) -> Result:
    request = input.request
    if not (
        is_user(request.principal, input.account)
        and request.action.lower() == "s3:getobject"
        and is_object(request.resource, input.bucket)
    ):
        return Result(decision="unsupported", rule="outside_model", issues=[
            "Requests require a same-account IAM user, s3:GetObject, and an object in the declared bucket."
        ])

    matches = []
    issues = []
    for source, ref, doc in documents(input):
        try:
            items = statements(doc)
        except Unsupported as error:
            issues.append(f"{ref}: {error}")
            continue
        for index, statement in enumerate(items):
            location = f"{ref}.Statement[{index}]"
            try:
                if matches_statement(input, source, statement):
                    matches.append(Evidence(ref=location, source=source, effect=statement["Effect"], statement=statement))
            except Unsupported as error:
                issues.append(f"{location}: {error}")

    if issues:
        return Result(decision="unsupported", rule="outside_model", issues=issues)
    if any(match.effect == "Deny" for match in matches):
        return Result(decision="explicit_deny", rule="matching_deny", matches=matches)
    grants = {match.source for match in matches}
    if "bucket" in grants:
        return Result(decision="allow", rule="direct_user_grant", matches=matches)
    if "identity" not in grants:
        return Result(decision="implicit_deny", rule="missing_grant", matches=matches)
    if input.policies.boundary is None:
        return Result(decision="allow", rule="identity_grant", matches=matches)
    if "boundary" in grants:
        return Result(decision="allow", rule="identity_and_boundary", matches=matches)
    return Result(decision="implicit_deny", rule="missing_boundary_allow", matches=matches)
