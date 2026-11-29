"""Versioned request and scenario schema shared by the API and fixtures."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Request(Model):
    id: str = Field(min_length=1)
    principal: str
    action: str
    resource: str


class Policies(Model):
    identity: list[dict[str, JsonValue]] = Field(default_factory=list)
    boundary: dict[str, JsonValue] | None = None
    bucket: dict[str, JsonValue] | None = None


class Context(Model):
    schema_version: Literal[1]
    account: str = Field(pattern=r"^[0-9]{12}$")
    bucket: str = Field(pattern=r"^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$")


class Evaluation(Context):
    request: Request
    policies: Policies


class Comparison(Context):
    requests: list[Request] = Field(min_length=1)
    before: Policies
    after: Policies


Decision = Literal["allow", "explicit_deny", "implicit_deny", "unsupported"]


class Evidence(Model):
    ref: str
    effect: Literal["Allow", "Deny"]
    source: Literal["identity", "boundary", "bucket"]
    statement: dict[str, JsonValue]


class Result(Model):
    decision: Decision
    rule: str
    matches: list[Evidence] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)
