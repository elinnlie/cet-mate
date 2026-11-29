import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)


def ask_ai(question: str) -> str:
    response = client.chat.completions.create(
        model="deepseek-flash",
        messages=[
            {"role": "user", "content": question},
        ],
    )
    return response.choices[0].message.content


def ask_ai_stream(question: str):
    yield from chat_stream([{"role": "user", "content": question}])


def chat_stream(messages: list[dict], model: str = "deepseek-flash", max_tokens: int | None = None):
    kwargs = {"model": model, "messages": messages, "stream": True}
    if max_tokens is not None:
        kwargs["max_tokens"] = max_tokens
    stream = client.chat.completions.create(**kwargs)
    for chunk in stream:
        if chunk.choices:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
