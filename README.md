# 本地 AI 助手：从 Chatbot 到 Agent

基于 Ollama + Streamlit 的本地大模型应用，逐步演进为带工具调用的 Agent。

## 功能

- 流式对话（逐字输出）+ 多轮上下文 + 历史裁剪（保留 system 与最近 6 轮）
- 三种模式：流式对话 / JSON 结构化 / 成绩分析 Agent
- 结构化输出：Ollama `format` + Pydantic 校验 + 失败回填重试
- 工具调用：模型自主决策 `score_stats`，含 few-shot 示例、最大步数与停止条件
- 可观测性：`logging` 记录每步决策与错误

## 快速开始

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
ollama pull qwen2.5:3b
streamlit run app.py
```

## 架构

```mermaid
graph LR
  A[.env 配置] --> B[llm.py 通信]
  C[prompts.py 提示词] --> D[app.py 界面]
  D --> E[st.session_state 历史]
  D --> F[agent.py 工具编排]
  F --> B
```

## 踩坑记录

1. 复制代码混入零宽字符导致静默退出 → 关键行手敲
2. 3b 模型不会判断工具调用 → 加 few-shot 示例 + JSON Schema 强约束
3. JSON 规则污染流式通道 → 决策与回答使用隔离的 system 提示词
4. Ollama 未启动时接口 500 → try/except 兜底 + 日志
5. 问题超出数据范围（如问英语成绩）→ 不编造数字，诚实拒答

## 当前局限

- 仅本地 3b 模型，复杂推理能力有限；成绩数据为内存 CSV 示例
- 工具集单一，尚未接入 MCP / 向量库
