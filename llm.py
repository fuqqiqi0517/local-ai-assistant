import os
import json
import requests
from dotenv import load_dotenv
from schemas import Reply

load_dotenv()
HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")


def ask_llm_stream(messages):
    try:
        resp = requests.post(
            f"{HOST}/api/chat",
            json={"model": MODEL, "messages": messages, "stream": True},
            stream=True,
            timeout=60,
        )
        resp.raise_for_status()
        for line in resp.iter_lines():
            if line:
                chunk = json.loads(line)
                if "message" in chunk:
                    yield chunk["message"]["content"]
    except Exception as e:
        yield f"调用失败：{e}"


def ask_llm_json(messages, max_retries=1):
    for attempt in range(max_retries + 1):
        raw = ""
        try:
            resp = requests.post(
                f"{HOST}/api/chat",
                json={
                    "model": MODEL,
                    "messages": messages,
                    "stream": False,
                    "format": Reply.model_json_schema(),
                },
                timeout=60,
            )
            resp.raise_for_status()
            raw = resp.json()["message"]["content"]
            return Reply.model_validate_json(raw)
        except Exception as e:
            if attempt == max_retries:
                raise
            messages = messages + [
                {"role": "assistant", "content": raw},
                {"role": "user", "content": f"上次输出不符合 JSON 格式，请严格按 schema 重新输出。错误：{e}"},
            ]
