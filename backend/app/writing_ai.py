import json

from .ai import chat_stream, get_client

VISION_MODEL = "deepseek-chat"


def recognize_image(image_b64: str, api_key: str | None = None) -> str:
    response = get_client(api_key).chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "请原样、逐字识别照片里的英文手写内容，只输出识别出的文字，保留段落和换行，不要翻译、不要解释、不要补充。若看不清某词用 [?] 标注。",
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"},
                    },
                ],
            }
        ],
        max_tokens=2000,
    )
    return (response.choices[0].message.content or "").strip()


def grade_writing(kind: str, prompt: str, text: str, api_key: str | None = None) -> dict:
    is_translation = kind == "translation"
    task = "翻译" if is_translation else "作文"
    dimensions = (
        ["准确度", "通顺度", "用词", "句式"]
        if is_translation
        else ["结构", "语法", "词汇", "内容"]
    )
    schema_hint = {
        "dimensions": [{"name": d, "score": 0, "comment": ""} for d in dimensions],
        "total": 0,
        "issues": [{"original": "", "problem": "", "suggestion": ""}],
        "polished": "",
        "overall": "",
    }
    system = (
        "你是大学英语四级阅卷老师。按四级评分标准批改学生"
        + task
        + "。严格只输出一个 JSON 对象，不要 Markdown 代码块、不要多余文字。"
        + "字段结构："
        + json.dumps(schema_hint, ensure_ascii=False)
        + "。total 为 100 分制总分；各 dimension score 为该项得分；"
        + "issues 列出具体语法/用词问题及修改建议（最多 8 条，没有问题则空数组）；"
        + "polished 是润色后的参考版本；overall 是一句总体评价。"
        + "所有文字用中文，polished 用英文。"
    )
    response = get_client(api_key).chat.completions.create(
        model=VISION_MODEL,
        messages=[
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": f"题目：{prompt}\n\n学生作答：\n{text}",
            },
        ],
        max_tokens=2000,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content or "{}"
    result = json.loads(raw)
    try:
        total = int(result.get("total", 0))
    except (TypeError, ValueError):
        total = 0
    return {"result": result, "score": total}


SPLIT_MARK = "<<<RESULT>>>"


def grade_writing_stream(kind: str, prompt: str, text: str, api_key: str | None = None):
    is_translation = kind == "translation"
    task = "翻译" if is_translation else "作文"
    dimensions = (
        ["准确度", "通顺度", "用词", "句式"]
        if is_translation
        else ["结构", "语法", "词汇", "内容"]
    )
    schema_hint = {
        "dimensions": [{"name": d, "score": 0, "comment": ""} for d in dimensions],
        "total": 0,
        "issues": [{"original": "", "problem": "", "suggestion": ""}],
        "polished": "",
        "overall": "",
    }
    system = (
        "你是大学英语四级阅卷老师。按四级评分标准批改学生" + task + "。\n"
        "先写一段 2-4 句的总体评语，指出主要优点和最需要改进的地方，用中文。\n"
        "然后另起一行只写分隔符 " + SPLIT_MARK + "，\n"
        "接着只输出一个 JSON 对象，不要 Markdown 代码块。字段结构："
        + json.dumps(schema_hint, ensure_ascii=False)
        + "。total 为 100 分制总分；各 dimension score 为该项得分；"
        + "issues 列出具体语法/用词问题及修改建议（最多 8 条，没有问题则空数组）；"
        + "polished 是润色后的参考版本；overall 是总体评价。"
        + "所有文字用中文，polished 用英文。"
    )
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"题目：{prompt}\n\n学生作答：\n{text}"},
    ]
    full = ""
    sent = 0
    for delta in chat_stream(messages, model=VISION_MODEL, max_tokens=2000, api_key=api_key):
        full += delta
        idx = full.find(SPLIT_MARK)
        boundary = idx if idx >= 0 else max(0, len(full) - len(SPLIT_MARK))
        if boundary > sent:
            yield ("delta", full[sent:boundary])
            sent = boundary

    if SPLIT_MARK in full:
        raw = full.split(SPLIT_MARK, 1)[1].strip()
    else:
        start = full.find("{")
        raw = full[start:].strip() if start >= 0 else "{}"
    try:
        result = json.loads(raw)
    except (ValueError, TypeError):
        result = {}
    try:
        total = int(result.get("total", 0))
    except (TypeError, ValueError):
        total = 0
    yield ("done", {"result": result, "score": total})
