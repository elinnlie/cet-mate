from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models.user import User
from ..schemas.study_plan import (
    GeneratePlanRequest,
    GoalCreate,
    GoalResponse,
    PlanResponse,
    PlanTaskResponse,
)
from ..services import study_plan as service

router = APIRouter(prefix="/api/plan", tags=["plan"])


@router.get("/goals", response_model=list[GoalResponse])
def list_goals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_goals(db, current_user.id)


@router.post("/goals", response_model=GoalResponse)
def create_goal(
    payload: GoalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.create_goal(
        db,
        current_user.id,
        {
            "exam_type": payload.exam_type,
            "target_score": payload.target_score,
            "exam_date": payload.exam_date,
        },
    )


@router.delete("/goals/{goal_id}", status_code=204)
def delete_goal(
    goal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service.delete_goal(db, current_user.id, goal_id)


@router.post("/generate", response_model=PlanResponse)
def generate_plan(
    payload: GeneratePlanRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.generate_plan(
        db,
        current_user.id,
        {
            "goal_id": payload.goal_id,
            "daily_words": payload.daily_words,
            "daily_questions": payload.daily_questions,
        },
    )


@router.get("/current", response_model=PlanResponse | None)
def current_plan(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.get_current_plan(db, current_user.id)


@router.patch("/tasks/{task_id}/complete", response_model=PlanTaskResponse)
def complete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return service.complete_task(db, current_user.id, task_id)
