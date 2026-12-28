from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.models.enums import EvaluationRound, RubricStatus

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class CriterionCreate(BaseModel):
    name: Name
    description: str = Field(default="", max_length=4000)
    max_marks: Decimal = Field(gt=0, max_digits=8, decimal_places=2)
    order_index: int | None = Field(default=None, ge=0)


class CriterionUpdate(BaseModel):
    name: Name | None = None
    description: str | None = Field(default=None, max_length=4000)
    max_marks: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    order_index: int | None = Field(default=None, ge=0)
    is_active: bool | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_explicit_nulls(cls, value):
        if isinstance(value, dict):
            null_fields = [field for field, field_value in value.items() if field_value is None]
            if null_fields:
                fields = ", ".join(sorted(null_fields))
                raise ValueError(f"Fields cannot be null: {fields}")
        return value


class CriterionReorder(BaseModel):
    criterion_ids: list[UUID] = Field(min_length=1)


class CriterionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    rubric_id: UUID
    name: str
    description: str
    max_marks: Decimal
    order_index: int
    is_active: bool


class RubricCreate(BaseModel):
    round: EvaluationRound


class RubricResponse(BaseModel):
    id: UUID
    round: EvaluationRound
    version: int
    status: RubricStatus
    max_total: Decimal
    criteria: list[CriterionResponse]
