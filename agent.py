import csv
import io
import json
import logging
import os
import requests
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()
HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

logging.basicConfig(
    filename="agent.log",
    level=logging.INFO,
    encoding="utf-8",
    format="%(asctime)s [%(levelname)s] %(message)s",
)

CSV_DATA = """姓名,科目,分数
张三,数学,85
李四,数学,92
王五,数学,76
赵六,数学,81
钱七,数学,67
孙八,数学,88
张三,语文,78
李四,语文,88
王五,语文,95
赵六,语文,84
钱七,语文,91
孙八,语文,73
"""


class ToolCall(BaseModel):
    need_tool: bool
    tool_name: str
    subject: str


DECISION_SYSTEM = """你是工具路由器，只负责判断是否需要调用工具，不要回答问题。
可用工具：score_stats(subject)，用于查询分数、平均分、最高分、最低分、成绩统计，subject 填"数学"或"语文"。
规则：如果上下文里已经有工具执行结果，必须输出 need_tool=false，禁止重复调用工具。
示例：
用户问："数学的平均分是多少？" 输出 {"need_tool": true, "tool_name": "score_stats", "subject": "数学"}
用户问："语文最高分是多少？" 输出 {"need_tool": true, "tool_name": "score_stats", "subject": "语文"}
用户问："你好" 输出 {"need_tool": false, "tool_name": "", "subject": ""}
"""

FINAL_SYSTEM = "你是成绩分析助手，根据已知信息用一句话中文回答用户，不要输出 JSON，不要提工具或 need_tool。"


def score_stats(subject):
    rows = list(csv.DictReader(io.StringIO(CSV_DATA)))
    if subject:
        rows = [r for r in rows if r["科目"] == subject]
    scores = [int(r["分数"]) for r in rows]
    if not scores:
        return {"error": f"没有找到科目：{subject}"}
    return {"subject": subject or "全部", "count": len(scores),
            "average": round(sum(scores) / len(scores), 2),
            "max": max(scores), "min": min(scores)}


def post_chat(messages, schema=None):
    payload = {"model": MODEL, "messages": messages, "stream": False}
    if schema is not None:
        payload["format"] = schema
    resp = requests.post(f"{HOST}/api/chat", json=payload, timeout=60)
    resp.raise_for_status()
    return resp.json()["message"]["content"]


def run_agent(question, max_steps=3):
    """返回 (最终回答, 执行步骤日志, 错误信息)"""
    history = [{"role": "user", "content": question}]
    tool_results = []
    steps = []
    try:
        for step in range(max_steps):
            raw = post_chat(
                [{"role": "system", "content": DECISION_SYSTEM}] + history,
                ToolCall.model_json_schema(),
            )
            call = ToolCall.model_validate_json(raw)
            msg = f"第{step+1}步 模型决策：{call.model_dump()}"
            steps.append(msg)
            logging.info(msg)
            if not call.need_tool:
                break
            result = score_stats(call.subject) if call.tool_name == "score_stats" else {"error": "未知工具"}
            msg = f"第{step+1}步 工具结果：{result}"
            steps.append(msg)
            logging.info(msg)
            tool_results.append(result)
            history.append({"role": "user", "content": f"工具执行结果：{json.dumps(result, ensure_ascii=False)}。已获得结果，禁止再次调用工具。"})

        final_messages = [
            {"role": "system", "content": FINAL_SYSTEM},
            {"role": "user", "content": question},
        ]
        if tool_results:
            final_messages.append({"role": "user", "content": "已知数据：" + json.dumps(tool_results, ensure_ascii=False)})
        answer = post_chat(final_messages)
        logging.info("最终回答：%s", answer)
        return answer, steps, None
    except Exception as e:
        logging.exception("Agent 执行失败")
        return None, steps, str(e)
