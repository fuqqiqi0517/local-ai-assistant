import streamlit as st
from llm import ask_llm_stream, ask_llm_json
from prompts import SYSTEM_PROMPT, JSON_SYSTEM_PROMPT
from agent import run_agent

st.set_page_config(page_title="我的本地 AI 助手")
st.title("我的本地 AI 助手")

mode = st.sidebar.radio("回复模式", ["流式对话", "JSON 结构化", "成绩分析 Agent"])

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": SYSTEM_PROMPT}]

for msg in st.session_state.messages:
    if msg["role"] == "system":
        continue
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("说点什么..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    sys_msgs = [m for m in st.session_state.messages if m["role"] == "system"]
    history = [m for m in st.session_state.messages if m["role"] != "system"]
    st.session_state.messages = sys_msgs + history[-12:]

    if mode == "流式对话":
        with st.chat_message("assistant"):
            answer = st.write_stream(ask_llm_stream(st.session_state.messages))
        st.session_state.messages.append({"role": "assistant", "content": answer})
    elif mode == "JSON 结构化":
        with st.chat_message("assistant"):
            try:
                json_messages = [
                    {"role": "system", "content": JSON_SYSTEM_PROMPT},
                    *[m for m in st.session_state.messages if m["role"] != "system"],
                ]
                r = ask_llm_json(json_messages)
                st.caption(f"意图：{r.intent}")
                st.markdown(r.answer)
                st.session_state.messages.append({"role": "assistant", "content": r.answer})
            except Exception as e:
                st.error(f"结构化解析失败：{e}")
    else:
        with st.chat_message("assistant"):
            answer, steps, error = run_agent(prompt)
            with st.expander("查看 Agent 执行过程"):
                for s in steps:
                    st.text(s)
            if error:
                st.error(f"执行失败：{error}")
            else:
                st.markdown(answer)
            st.session_state.messages.append({"role": "assistant", "content": answer or "执行失败"})
