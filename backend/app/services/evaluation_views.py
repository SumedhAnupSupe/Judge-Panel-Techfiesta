from decimal import Decimal

from app.models import Assignment, Evaluation, Rubric
from app.schemas.evaluation import (
    AuditEventResponse,
    CriterionScoreResponse,
    EvaluationDetailResponse,
    EvaluationResponse,
)
from app.schemas.judge import JudgeAssignmentResponse


def evaluation_response(evaluation: Evaluation) -> EvaluationResponse:
    marks = {mark.criterion_id: mark.marks for mark in evaluation.marks}
    criteria = sorted(evaluation.rubric.criteria, key=lambda item: item.order_index)
    return EvaluationResponse(
        id=evaluation.id,
        assignment_id=evaluation.assignment_id,
        rubric_id=evaluation.rubric_id,
        rubric_version=evaluation.rubric.version,
        round=evaluation.assignment.round,
        status=evaluation.status,
        total_score=evaluation.total_score,
        max_total=evaluation.max_total,
        comments=evaluation.comments,
        submitted_at=evaluation.submitted_at,
        updated_at=evaluation.updated_at,
        marks=[
            CriterionScoreResponse(
                id=criterion.id,
                name=criterion.name,
                description=criterion.description,
                max_marks=criterion.max_marks,
                marks=marks.get(criterion.id),
                is_active=criterion.is_active,
                order_index=criterion.order_index,
            )
            for criterion in criteria
        ],
    )


def rubric_criteria(rubric: Rubric) -> list[CriterionScoreResponse]:
    return [
        CriterionScoreResponse(
            id=criterion.id,
            name=criterion.name,
            description=criterion.description,
            max_marks=criterion.max_marks,
            marks=None,
            is_active=criterion.is_active,
            order_index=criterion.order_index,
        )
        for criterion in sorted(rubric.criteria, key=lambda item: item.order_index)
    ]


def judge_assignment_response(
    assignment: Assignment,
    *,
    rubric: Rubric,
    evaluation: Evaluation | None,
) -> JudgeAssignmentResponse:
    status = evaluation.status.value if evaluation is not None else "not_started"
    problem = assignment.team.problem_statement
    return JudgeAssignmentResponse(
        assignment_id=assignment.id,
        assignment_external_id=assignment.external_id,
        judge_id=assignment.judge_id,
        team_id=assignment.team_id,
        team_external_id=assignment.team.external_id,
        team_name=assignment.team.name,
        college=assignment.team.college,
        domain=assignment.team.domain,
        round=assignment.round,
        status=status,
        evaluation=evaluation_response(evaluation) if evaluation else None,
        rubric_id=rubric.id,
        rubric_version=rubric.version,
        rubric_max_total=sum(
            (criterion.max_marks for criterion in rubric.criteria if criterion.is_active),
            Decimal("0"),
        ),
        criteria=evaluation_response(evaluation).marks if evaluation else rubric_criteria(rubric),
        problem_statement_title=problem.title if problem else None,
        problem_statement_description=problem.description if problem else None,
        submission_url=assignment.team.submission_url,
        presentation_url=assignment.team.presentation_url,
    )


def evaluation_detail_response(evaluation: Evaluation) -> EvaluationDetailResponse:
    assignment = evaluation.assignment
    team = assignment.team
    problem = team.problem_statement
    return EvaluationDetailResponse(
        **evaluation_response(evaluation).model_dump(),
        assignment_external_id=assignment.external_id,
        judge_id=assignment.judge_id,
        judge_name=assignment.judge.name,
        team_id=team.id,
        team_external_id=team.external_id,
        team_name=team.name,
        college=team.college,
        domain=team.domain,
        problem_statement_title=problem.title if problem else None,
        problem_statement_description=problem.description if problem else None,
        submission_url=team.submission_url,
        presentation_url=team.presentation_url,
        audit_history=[
            AuditEventResponse(
                id=event.id,
                actor_id=event.actor_id,
                actor_type=event.actor_type.value,
                action=event.action.value,
                reason=event.reason,
                old_values=event.old_values,
                new_values=event.new_values,
                created_at=event.created_at,
            )
            for event in evaluation.audit_events
        ],
    )
