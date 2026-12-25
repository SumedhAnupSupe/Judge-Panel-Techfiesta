from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import Principal, get_authorized_evaluation, require_judge
from app.database.session import get_db
from app.models import Evaluation
from app.schemas.evaluation import (
    EvaluationDetailResponse,
    EvaluationDraftRequest,
    EvaluationResponse,
    EvaluationSubmitRequest,
)
from app.services.evaluation_views import evaluation_detail_response, evaluation_response
from app.services.evaluations import save_draft, submit_evaluation

router = APIRouter(prefix="/evaluations", tags=["Evaluations"])


@router.get("/{evaluation_id}", response_model=EvaluationDetailResponse)
def get_evaluation(
    evaluation: Evaluation = Depends(get_authorized_evaluation),
    principal: Principal = Depends(require_judge),
    db: Session = Depends(get_db),
):
    from app.services.evaluations import load_evaluation

    return evaluation_detail_response(load_evaluation(db, evaluation.id))


@router.patch("/{evaluation_id}/draft", response_model=EvaluationResponse)
def update_evaluation_draft(
    data: EvaluationDraftRequest,
    evaluation: Evaluation = Depends(get_authorized_evaluation),
    principal: Principal = Depends(require_judge),
    db: Session = Depends(get_db),
):
    return evaluation_response(save_draft(db, evaluation.id, data, actor_id=principal.id))


@router.post("/{evaluation_id}/submit", response_model=EvaluationResponse)
def submit_evaluation_endpoint(
    data: EvaluationSubmitRequest,
    evaluation: Evaluation = Depends(get_authorized_evaluation),
    principal: Principal = Depends(require_judge),
    db: Session = Depends(get_db),
):
    return evaluation_response(submit_evaluation(db, evaluation.id, actor_id=principal.id))
