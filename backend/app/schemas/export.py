from typing import Any

from pydantic import BaseModel


class EvaluationExport(BaseModel):
    contract_version: str
    round: str | None
    assignments: list[dict[str, Any]]
    submitted_evaluations: list[dict[str, Any]]
