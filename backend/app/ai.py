import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

BASE_URL = "https://api.deepseek.com"


class MissingAIKey(Exception):
    """请求里没带 AI Key。"""


def has_key(api_key: str | None) -> bool:
    return bool((api_key or "").strip())


def get_client(api_key: str | None) -> OpenAI:
    key = (api_key or "").strip()
    if not key:
        raise MissingAIKey()
    return OpenAI(api_key=key, base_url=BASE_URL)


def ask_ai(question: str, api_key: str | None = None) -> str:
    response = get_client(api_key).chat.completions.create(
        model="deepseek-flash",
        messages=[
            {"role": "user", "content": question},
        ],
    )
    return response.choices[0].message.content


def ask_ai_stream(question: str, api_key: str | None = None):
    yield from chat_stream([{"role": "user", "content": question}], api_key=api_key)


def chat_stream(
    messages: list[dict],
    model: str = "deepseek-flash",
    max_tokens: int | None = None,
    api_key: str | None = None,
):
    kwargs = {"model": model, "messages": messages, "stream": True}
    if max_tokens is not None:
        kwargs["max_tokens"] = max_tokens
    stream = get_client(api_key).chat.completions.create(**kwargs)
    for chunk in stream:
        if chunk.choices:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
