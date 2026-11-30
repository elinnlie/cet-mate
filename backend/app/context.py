"""构建 AI 对话上下文：学情 + 当前题目 + 历史消息。"""

from sqlalchemy.orm import Session

from .repositories import analytics as analytics_repo
from .repositories import question as question_repo

MAX_HISTORY = 12
MAX_CONTENT = 1200


def _clip(text: str | None, limit: int = MAX_CONTENT) -> str:
    if not text:
        return ""
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit] + "…"


def build_study_context(db: Session, user_id: int) -> str:
    total, correct = analytics_repo.count_answers(db, user_id)
    learned = analytics_repo.count_learned_words(db, user_id)
    accuracy = round(correct / total * 100) if total else 0
    by_type = analytics_repo.accuracy_by_type(db, user_id)
    overall = correct / total if total else 0
    weak = sorted(
        [(name or "未分类", right / count) for name, count, right in by_type if count],
        key=lambda x: x[1],
    )
    weak = [(name, rate) for name, rate in weak if rate < max(overall, 0.6)][:3]
    weak_text = "、".join(f"{name}{round(rate * 100)}%" for name, rate in weak) or "暂无明显薄弱题型"
    return (
        f"该学生累计答题 {total} 道，正确率 {accuracy}%，已学单词 {learned} 个。"
        f"较弱的题型：{weak_text}。回答时据此调整讲解深度，对薄弱题型多给思路提示。"
    )


def build_question_context(db: Session, question_id: int | None) -> str:
    if not question_id:
        return ""
    q = question_repo.get_question(db, question_id)
    if q is None:
        return ""
    head = f"【学生当前正在看这道题】{q.year or ''} 年 {q.exam_type} {q.question_type or ''} 第 {q.question_no or '?'} 题。"
    parts = [head]
    if q.material_id:
        material = question_repo.get_material(db, q.material_id)
        if material:
            parts.append(f"文章/材料：{_clip(material.content, 1600)}")
    parts.append(f"题干：{_clip(q.content)}")
    opts = question_repo.options_by_question(db, [q.id]).get(q.id, [])
    if opts:
        parts.append("选项：" + "  ".join(f"{o.option_label}. {_clip(o.option_content, 200)}" for o in opts))
    if q.explanation:
        parts.append(f"参考答案：{q.answer}；解析：{_clip(q.explanation)}")
    else:
        parts.append(f"参考答案：{q.answer}")
    return "\n".join(parts)


def build_system_prompt(db: Session, user_id: int, question_id: int | None) -> str:
    study = build_study_context(db, user_id)
    question = build_question_context(db, question_id)
    role = (
        "你是「CET-Mate」里的四六级学习助手。用中文回答，简洁、有条理；"
        "讲题时先给结论再讲思路，必要时指出考点。不要编造题目里没有的信息。"
    )
    blocks = [role, "【学情】" + study]
    if question:
        blocks.append("【当前题目】\n" + question)
    return "\n\n".join(blocks)


def build_messages(db: Session, conversation_id: int, content: str, system: str) -> list[dict]:
    history = [m for m in ([
        {"role": m.role, "content": m.content}
        for m in _history_rows(db, conversation_id)
        if m.status != "failed"
    ]) if m["role"] in ("user", "assistant") and m["content"].strip()]
    history = history[-MAX_HISTORY:]
    messages = [{"role": "system", "content": system}]
    messages.extend(history)
    messages.append({"role": "user", "content": content})
    return messages


def _history_rows(db: Session, conversation_id: int):
    from .repositories.conversation import list_messages
    return list_messages(db, conversation_id)
