from datetime import date

from sqlalchemy.orm import Session

from ..models.study_plan import StudyPlan, StudyTask
from ..models.user import ExamGoal


def list_active_goals(db: Session, user_id: int) -> list[ExamGoal]:
    return (
        db.query(ExamGoal)
        .filter(ExamGoal.user_id == user_id, ExamGoal.status == "active")
        .order_by(ExamGoal.created_at.desc())
        .all()
    )


def get_goal(db: Session, user_id: int, goal_id: int) -> ExamGoal | None:
    return (
        db.query(ExamGoal)
        .filter(ExamGoal.user_id == user_id, ExamGoal.id == goal_id)
        .first()
    )


def add_goal(
    db: Session,
    user_id: int,
    exam_type: str,
    target_score: int | None,
    exam_date: date | None,
) -> ExamGoal:
    goal = ExamGoal(
        user_id=user_id,
        exam_type=exam_type,
        target_score=target_score,
        exam_date=exam_date,
        status="active",
    )
    db.add(goal)
    return goal


def remove_goal(db: Session, goal: ExamGoal) -> None:
    db.delete(goal)


def add_plan(
    db: Session,
    user_id: int,
    title: str,
    start_date: date,
    end_date: date,
) -> StudyPlan:
    plan = StudyPlan(
        user_id=user_id,
        title=title,
        start_date=start_date,
        end_date=end_date,
        status="active",
    )
    db.add(plan)
    db.flush()
    return plan


def add_task(
    db: Session,
    plan_id: int,
    task_type: str,
    title: str,
    scheduled_date: date,
) -> StudyTask:
    task = StudyTask(
        plan_id=plan_id,
        task_type=task_type,
        title=title,
        scheduled_date=scheduled_date,
        status="pending",
    )
    db.add(task)
    return task


def get_active_plan(db: Session, user_id: int) -> StudyPlan | None:
    return (
        db.query(StudyPlan)
        .filter(StudyPlan.user_id == user_id, StudyPlan.status == "active")
        .order_by(StudyPlan.created_at.desc())
        .first()
    )


def deactivate_plans(db: Session, user_id: int) -> None:
    for plan in (
        db.query(StudyPlan)
        .filter(StudyPlan.user_id == user_id, StudyPlan.status == "active")
        .all()
    ):
        plan.status = "completed"


def list_tasks(db: Session, plan_id: int) -> list[StudyTask]:
    return (
        db.query(StudyTask)
        .filter(StudyTask.plan_id == plan_id)
        .order_by(StudyTask.scheduled_date, StudyTask.id)
        .all()
    )


def get_user_task(db: Session, user_id: int, task_id: int) -> StudyTask | None:
    return (
        db.query(StudyTask)
        .join(StudyPlan, StudyPlan.id == StudyTask.plan_id)
        .filter(StudyPlan.user_id == user_id, StudyTask.id == task_id)
        .first()
    )
