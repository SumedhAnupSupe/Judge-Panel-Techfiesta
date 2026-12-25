import csv
import io
import json
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import Principal, require_admin
from app.database.session import get_db
from app.models import Assignment, Evaluation, EvaluationMark, Rubric
from app.models.enums import EvaluationRound, EvaluationStatus
from app.schemas.export import EvaluationExport

router = APIRouter(prefix="/admin/exports", tags=["Admin Exports"])
CSV_FIELDS = [
    "assignment_id", "assignment_external_id", "round", "team_id", "team_external_id",
    "judge_id", "judge_external_id", "assignment_status", "evaluation_id", "submitted_at",
    "rubric_id", "rubric_version", "evaluation_total_score", "evaluation_max_total",
    "criterion_marks_json",
]


def _json_compatible(value: Any) -> Any:
    """Convert Decimal values to JSON numbers while preserving nested structures."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {key: _json_compatible(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_compatible(item) for item in value]
    return value


def _decimal_text(value: Decimal | int | float | str) -> str:
    return f"{Decimal(str(value)):.2f}"


def _export_data(db: Session, round: EvaluationRound | None) -> dict[str, Any]:
    statement = select(Assignment).options(
        joinedload(Assignment.judge),
        joinedload(Assignment.team),
        joinedload(Assignment.evaluation)
        .joinedload(Evaluation.rubric)
        .selectinload(Rubric.criteria),
        joinedload(Assignment.evaluation).selectinload(Evaluation.marks).joinedload(EvaluationMark.criterion),
    ).order_by(Assignment.team_id, Assignment.judge_id, Assignment.id)
    if round is not None:
        statement = statement.where(Assignment.round == round)
    assignments = db.scalars(statement).unique().all()
    assignment_rows: list[dict[str, Any]] = []
    submitted_rows: list[dict[str, Any]] = []
    for assignment in assignments:
        evaluation = assignment.evaluation
        state = evaluation.status.value if evaluation else "not_evaluated"
        assignment_row = {
            "assignment_id": str(assignment.id),
            "assignment_external_id": assignment.external_id,
            "round": assignment.round.value,
            "team_id": str(assignment.team_id),
            "team_external_id": assignment.team.external_id,
            "judge_id": str(assignment.judge_id),
            "judge_external_id": assignment.judge.external_id,
            "assignment_status": state,
        }
        assignment_rows.append(assignment_row)
        if evaluation is None or evaluation.status != EvaluationStatus.SUBMITTED:
            continue
        marks = [
            {
                "criterion_id": str(mark.criterion_id),
                "marks": mark.marks,
                "max_marks": mark.criterion.max_marks,
            }
            for mark in sorted(evaluation.marks, key=lambda item: item.criterion.order_index)
        ]
        submitted_rows.append({
            **assignment_row,
            "evaluation_id": str(evaluation.id),
            "submitted_at": (
                evaluation.submitted_at.isoformat() if evaluation.submitted_at else None
            ),
            "rubric_id": str(evaluation.rubric_id),
            "rubric_version": evaluation.rubric.version,
            "evaluation_total_score": evaluation.total_score,
            "evaluation_max_total": evaluation.max_total,
            "criterion_marks": marks,
        })
    return {
        "contract_version": "1.0",
        "round": round.value if round is not None else None,
        "assignments": assignment_rows,
        "submitted_evaluations": submitted_rows,
    }


@router.get("/evaluations")
def export_evaluations(
    format: str = Query(default="json", pattern="^(json|csv)$"),
    round: EvaluationRound | None = None,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    data = _export_data(db, round)
    if format == "json":
        validated = EvaluationExport.model_validate(data).model_dump()
        return JSONResponse(content=_json_compatible(validated))

    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=CSV_FIELDS, extrasaction="ignore")
    writer.writeheader()
    submitted_by_assignment = {
        item["assignment_id"]: item for item in data["submitted_evaluations"]
    }
    for assignment in data["assignments"]:
        submitted = submitted_by_assignment.get(assignment["assignment_id"])
        row = {**assignment}
        if submitted:
            row.update({
                "evaluation_id": submitted["evaluation_id"],
                "submitted_at": submitted["submitted_at"],
                "rubric_id": submitted["rubric_id"],
                "rubric_version": submitted["rubric_version"],
                "evaluation_total_score": _decimal_text(submitted["evaluation_total_score"]),
                "evaluation_max_total": _decimal_text(submitted["evaluation_max_total"]),
                "criterion_marks_json": json.dumps(
                    [
                        {
                            "criterion_id": mark["criterion_id"],
                            "marks": float(mark["marks"]),
                            "max_marks": float(mark["max_marks"]),
                        }
                        for mark in submitted["criterion_marks"]
                    ],
                    separators=(",", ":"),
                ),
            })
        else:
            row["criterion_marks_json"] = ""
        writer.writerow(row)
    headers = {"Content-Disposition": "attachment; filename=techfiesta-evaluations.csv"}
    return Response(
        content=output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers=headers,
    )
