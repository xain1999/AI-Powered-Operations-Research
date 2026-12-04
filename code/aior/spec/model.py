"""A JSON schema for optimization models. An assistant fills it in;
code checks it. Expressions are plain text, for example
    sum(p in P: a[r,p] * x[p]) <= u[r]
"""
from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field


class SetDecl(BaseModel):
    name: str = Field(description="Capital letter, e.g. P")
    index: str = Field(description="Matching index, e.g. p")
    description: str
    elements: list[str] = []


class ParamDecl(BaseModel):
    name: str
    indices: list[str] = Field(description="Set names, in order")
    unit: str
    description: str


class VarDecl(BaseModel):
    name: str
    indices: list[str]
    domain: Literal["nonnegative", "real", "integer", "binary"]
    unit: str
    description: str


class Objective(BaseModel):
    sense: Literal["max", "min"]
    expression: str
    unit: str
    requirements: list[str]


class ConstraintDecl(BaseModel):
    id: str
    description: str
    for_all: list[str] = Field(description="Indices, e.g. ['r']")
    expression: str
    requirements: list[str]


class ModelSpec(BaseModel):
    name: str
    sets: list[SetDecl]
    parameters: list[ParamDecl]
    variables: list[VarDecl]
    objective: Objective
    constraints: list[ConstraintDecl]
    assumptions: list[str] = []


def parse_spec(text: str) -> ModelSpec:
    """Read a reply, tolerating a ```json fence around it."""
    body = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    return ModelSpec.model_validate_json(body)
