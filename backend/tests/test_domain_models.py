from sqlalchemy import UniqueConstraint

from app.database.base import Base
from app.models import (
    Assignment,
    Evaluation,
    EvaluationAudit,
    EvaluationMark,
    EvaluationRound,
    Judge,
    ProblemStatement,
    Rubric,
    Team,
)


def _unique_column_sets(model: type) -> set[frozenset[str]]:
    return {
        frozenset(constraint.columns.keys())
        for constraint in model.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    }


def test_all_ps03_domain_entities_are_registered() -> None:
    expected = {
        "judges",
        "teams",
        "problem_statements",
        "assignments",
        "rubrics",
        "criteria",
        "evaluations",
        "evaluation_marks",
        "evaluation_audit",
    }
    assert expected.issubset(Base.metadata.tables)


def test_assignment_is_unique_per_team_judge_and_round() -> None:
    assert frozenset({"team_id", "judge_id", "round"}) in _unique_column_sets(Assignment)


def test_only_one_evaluation_can_exist_per_assignment() -> None:
    assert frozenset({"assignment_id"}) in _unique_column_sets(Evaluation)


def test_rubric_versions_are_unique_per_round() -> None:
    assert frozenset({"round", "version"}) in _unique_column_sets(Rubric)


def test_marks_are_unique_per_evaluation_and_criterion() -> None:
    assert frozenset({"evaluation_id", "criterion_id"}) in _unique_column_sets(EvaluationMark)


def test_round_values_match_the_product_specification() -> None:
    assert {round_type.value for round_type in EvaluationRound} == {"online", "offline"}


def test_team_and_judge_are_linked_to_assignments() -> None:
    assert Assignment.team.property.mapper.class_ is Team
    assert Assignment.judge.property.mapper.class_ is Judge
    assert Team.problem_statement.property.mapper.class_ is ProblemStatement


def test_evaluation_retains_its_rubric_version() -> None:
    assert Evaluation.rubric.property.mapper.class_ is Rubric
    assert Evaluation.assignment.property.mapper.class_ is Assignment


def test_audit_is_attached_to_evaluation_history() -> None:
    assert EvaluationAudit.evaluation.property.mapper.class_ is Evaluation
