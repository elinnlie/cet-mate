from fastapi import HTTPException
from sqlalchemy.orm import Session

import json

from ..ai import ask_ai, ask_ai_stream
from .translation_seed import seed_translation
from ..repositories.question import (
    add_study_record,
    get_by_ids,
    get_material,
    get_paper,
    get_question,
    list_materials,
    list_papers,
    list_questions,
    latest_study_record,
    list_wrong_questions,
    options_by_question,
    remove_wrong_question,
    upsert_wrong_question,
)


def get_questions(
    db: Session, exam_type: str | None, question_type: str | None, paper_id: int | None = None
) -> dict:
    questions = list_questions(db, exam_type, question_type, paper_id)
    options = options_by_question(db, [q.id for q in questions])
    return {
        "questions": [
            {
                "id": q.id,
                "question_no": q.question_no,
                "exam_type": q.exam_type,
                "year": q.year,
                "question_type": q.question_type,
                "pdf_file": q.pdf_file,
                "page_no": q.page_no,
                "content": q.content,
                "material_id": q.material_id,
                "options": [
                    {"label": o.option_label, "content": o.option_content} for o in options.get(q.id, [])
                ],
            }
            for q in questions
        ],
        "total": len(questions),
    }


def get_paper_list(db: Session, exam_type: str | None = None) -> list[dict]:
    return [
        {
            "id": p.id,
            "exam_type": p.exam_type,
            "year": p.year,
            "month": p.month,
            "set_no": p.set_no,
            "title": p.title,
            "source_pdf": p.source_pdf,
            "answer_pdf": p.answer_pdf,
            "total_questions": p.total_questions,
        }
        for p in list_papers(db, exam_type)
    ]


def get_paper_detail(db: Session, paper_id: int) -> dict:
    paper = get_paper(db, paper_id)
    if paper is None:
        raise HTTPException(status_code=404, detail="试卷不存在")
    return {
        "id": paper.id,
        "exam_type": paper.exam_type,
        "year": paper.year,
        "month": paper.month,
        "set_no": paper.set_no,
        "title": paper.title,
        "source_pdf": paper.source_pdf,
        "answer_pdf": paper.answer_pdf,
        "total_questions": paper.total_questions,
        "materials": [
            {
                "id": m.id,
                "kind": m.kind,
                "title": m.title,
                "content": m.content,
                "translation": m.translation,
            }
            for m in list_materials(db, paper.id)
        ],
    }


def generate_translation(db: Session, material_id: int, api_key: str = "") -> dict:
    material = get_material(db, material_id)
    if material is None:
        raise HTTPException(status_code=404, detail="材料不存在")

    if material.translation:
        return {"material_id": material.id, "translation": material.translation, "source": "ai"}

    seeded = seed_translation(material)
    if seeded:
        material.translation = seeded
        db.commit()
        return {"material_id": material.id, "translation": seeded, "source": "seed"}

    prompt = (
        "把下面这篇英语短文翻译成中文。要求：\n"
        "1. 保留原文的段落，段落之间空一行；\n"
        "2. 译文通顺自然，符合中文表达习惯，不要逐词硬译；\n"
        "3. 只输出译文，不要加任何解释、标题或英文原文。\n\n"
        f"{material.content}"
    )
    text = ask_ai(prompt, api_key=api_key).strip()

    material.translation = text
    db.commit()
    return {"material_id": material.id, "translation": text, "source": "ai"}


def _sse(obj: dict) -> str:
    return "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"


def generate_translation_stream(db: Session, material_id: int, api_key: str = ""):
    material = get_material(db, material_id)
    if material is None:
        raise HTTPException(status_code=404, detail="材料不存在")

    prompt = (
        "把下面这篇英语短文翻译成中文。要求：\n"
        "1. 保留原文的段落，段落之间空一行；\n"
        "2. 译文通顺自然，符合中文表达习惯，不要逐词硬译；\n"
        "3. 只输出译文，不要加任何解释、标题或英文原文。\n\n"
        f"{material.content}"
    )

    def event_stream():
        if material.translation:
            yield _sse({"done": True, "translation": material.translation, "source": "ai"})
            return
        seeded = seed_translation(material)
        if seeded:
            material.translation = seeded
            db.commit()
            yield _sse({"done": True, "translation": seeded, "source": "seed"})
            return
        full = ""
        try:
            for delta in ask_ai_stream(prompt, api_key=api_key):
                full += delta
                yield _sse({"delta": delta})
        except Exception:
            if not full:
                full = "翻译服务暂时不可用，请稍后再试。"
                yield _sse({"delta": full})
        text = full.strip()
        material.translation = text
        db.commit()
        yield _sse({"done": True, "translation": text, "source": "ai"})

    return event_stream()


def generate_explanation(db: Session, question_id: int, api_key: str = "") -> dict:
    question = get_question(db, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="题目不存在")

    if question.explanation:
        return {
            "question_id": question.id,
            "explanation": question.explanation,
            "source": question.explanation_source or "ai",
        }

    if not (question.content or "").strip():
        raise HTTPException(status_code=400, detail="该题暂无题干，无法生成解析")

    material = get_material(db, question.material_id)
    options = options_by_question(db, [question.id]).get(question.id, [])
    option_text = "\n".join(f"{o.option_label}. {o.option_content}" for o in options)

    prompt = (
        "你是一位四六级阅读老师，请用中文讲解这道题，控制在 200 字以内，分三点：\n"
        "1. 正确答案为什么对，引用原文关键句；\n"
        "2. 其他选项为什么错，每个选项一句话；\n"
        "3. 这类题的解题技巧，一句话。\n\n"
        f"文章：\n{material.content if material else '（无）'}\n\n"
        f"题目：{question.content}\n{option_text}\n正确答案：{question.answer}"
    )
    text = ask_ai(prompt, api_key=api_key).strip()

    question.explanation = text
    question.explanation_source = "ai"
    db.commit()
    return {"question_id": question.id, "explanation": text, "source": "ai"}


def get_question_context(db: Session, user_id: int, question_id: int) -> dict:
    """当前题卡片：题干/选项/答案/解析 + 用户最近作答。"""
    question = get_question(db, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="题目不存在")
    options = options_by_question(db, [question.id]).get(question.id, [])
    record = latest_study_record(db, user_id, question.id)
    return {
        "questionId": question.id,
        "questionNo": question.question_no,
        "questionType": question.question_type,
        "year": question.year,
        "pdfFile": question.pdf_file,
        "pageNo": question.page_no,
        "paperId": question.paper_id,
        "content": question.content,
        "options": [{"label": o.option_label, "content": o.option_content} for o in options],
        "answer": question.answer,
        "hasExplanation": bool((question.explanation or "").strip()),
        "userAnswer": record.user_answer if record else None,
        "isCorrect": bool(record.is_correct) if record else None,
        "answeredAt": int(record.created_at.timestamp() * 1000) if record else None,
    }


def submit_answers(db: Session, user_id: int, answers: list[dict]) -> dict:
    ids = [a["question_id"] for a in answers]
    questions = get_by_ids(db, ids)
    if len(questions) != len(set(ids)):
        raise HTTPException(status_code=404, detail="部分题目不存在")

    results = []
    correct_count = 0
    for a in answers:
        q = questions[a["question_id"]]
        user_answer = a["answer"].strip().upper()
        is_correct = user_answer == q.answer.strip().upper()

        add_study_record(db, user_id, q.id, user_answer, is_correct)
        upsert_wrong_question(db, user_id, q.id, is_correct)
        if is_correct:
            correct_count += 1

        results.append(
            {
                "question_id": q.id,
                "question_no": q.question_no,
                "user_answer": user_answer,
                "correct_answer": q.answer,
                "is_correct": is_correct,
            }
        )

    db.commit()
    total = len(answers)
    return {
        "total": total,
        "correct": correct_count,
        "accuracy": round(correct_count / total, 4) if total else 0.0,
        "results": results,
    }


def get_wrong_words(db: Session, user_id: int) -> list[dict]:
    rows = list_wrong_questions(db, user_id)
    return [
        {
            "id": wrong.id,
            "question_id": q.id,
            "question_no": q.question_no,
            "question_type": q.question_type,
            "content": q.content,
            "pdf_file": q.pdf_file,
            "page_no": q.page_no,
            "wrong_count": wrong.wrong_count,
            "status": wrong.status,
        }
        for wrong, q in rows
    ]


def remove_wrong_word(db: Session, user_id: int, question_id: int) -> None:
    if not remove_wrong_question(db, user_id, question_id):
        raise HTTPException(status_code=404, detail="错题不存在")
    db.commit()
