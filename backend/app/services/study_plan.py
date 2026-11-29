from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..models.user import UserProfile
from ..repositories import study_plan as repo


def _word_goal(db: Session, user_id: int) -> int:
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    return profile.daily_new_word_goal if profile else 20


def _goal_dict(goal) -> dict:
    return {
        "id": goal.id,
        "exam_type": goal.exam_type,
        "target_score": goal.target_score,
        "exam_date": goal.exam_date,
        "status": goal.status,
    }


def _plan_dict(db: Session, plan) -> dict:
    word_goal = _word_goal(db, plan.user_id)
    tasks = []
    for task in repo.list_tasks(db, plan.id):
        title = task.title
        if task.task_type == "vocabulary":
            title = f"背 {word_goal} 个单词"
        tasks.append(
            {
                "id": task.id,
                "task_type": task.task_type,
                "title": title,
                "scheduled_date": task.scheduled_date,
                "status": task.status,
            }
        )
    return {
        "id": plan.id,
        "title": plan.title,
        "start_date": plan.start_date,
        "end_date": plan.end_date,
        "status": plan.status,
        "tasks": tasks,
    }


def get_goals(db: Session, user_id: int) -> list[dict]:
    return [_goal_dict(goal) for goal in repo.list_active_goals(db, user_id)]


def create_goal(db: Session, user_id: int, data: dict) -> dict:
    goal = repo.add_goal(
        db,
        user_id,
        data["exam_type"],
        data.get("target_score"),
        data.get("exam_date"),
    )
    db.commit()
    db.refresh(goal)
    return _goal_dict(goal)


def delete_goal(db: Session, user_id: int, goal_id: int) -> None:
    goal = repo.get_goal(db, user_id, goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail="目标不存在")
    repo.remove_goal(db, goal)
    db.commit()


def generate_plan(db: Session, user_id: int, data: dict) -> dict:
    goal = repo.get_goal(db, user_id, data["goal_id"])
    if not goal:
        raise HTTPException(status_code=404, detail="目标不存在")

    today = date.today()
    exam_date = goal.exam_date or today + timedelta(days=30)
    days = (exam_date - today).days
    if days <= 0:
        raise HTTPException(status_code=400, detail="考试日期已过，请新建目标")
    days = min(days, 30)

    repo.deactivate_plans(db, user_id)
    plan = repo.add_plan(
        db,
        user_id,
        f"{goal.exam_type} 备考计划",
        today,
        today + timedelta(days=days - 1),
    )
    word_goal = _word_goal(db, user_id)
    for offset in range(days):
        scheduled = today + timedelta(days=offset)
        repo.add_task(
            db, plan.id, "vocabulary", f"背 {word_goal} 个单词", scheduled
        )
        repo.add_task(
            db, plan.id, "question", f"做 {data['daily_questions']} 道题", scheduled
        )

    db.commit()
    db.refresh(plan)
    return _plan_dict(db, plan)


def get_current_plan(db: Session, user_id: int) -> dict | None:
    plan = repo.get_active_plan(db, user_id)
    return _plan_dict(db, plan) if plan else None


def complete_task(db: Session, user_id: int, task_id: int) -> dict:
    task = repo.get_user_task(db, user_id, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    task.status = "done"
    db.commit()
    db.refresh(task)
    return {
        "id": task.id,
        "task_type": task.task_type,
        "title": task.title,
        "scheduled_date": task.scheduled_date,
        "status": task.status,
    }
