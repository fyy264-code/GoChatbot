import streamlit as st

from src.services.chat_service import get_chat_service
from src.components.ui import setup_page
from src.services.service_errors import DeepSeekServiceError


setup_page("AI 老师", "💬", active="AI 老师")
st.markdown(
    """
    <section class="gc-tutor-hero">
      <div>
        <div class="gc-eyebrow">INTELLIGENT GO TUTOR</div>
        <h1>AI 围棋导师</h1>
        <div class="gc-tutor-subtitle">DeepSeek 驱动的智能围棋学习助手</div>
        <p class="gc-tutor-description">
          结合 RAG 知识库，为用户提供规则讲解、棋理分析、布局指导和训练建议。
        </p>
      </div>
      <div class="gc-tutor-mark">AI</div>
    </section>
    """,
    unsafe_allow_html=True,
)

capability_columns = st.columns(3)
capabilities = [
    ("📖", "围棋知识问答", "规则、术语、历史文化"),
    ("🧠", "棋理智能分析", "布局、死活、手筋"),
    ("🔍", "RAG 知识增强", "本地资料检索，提高回答准确性"),
]
for column, (icon, title, description) in zip(capability_columns, capabilities):
    with column:
        st.markdown(
            f"""
            <div class="gc-mini-card">
              <h3>{icon} {title}</h3>
              <p>{description}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown(
    """
    <div class="gc-chat-heading">
      <strong>导师对话</strong>
      <span class="gc-online">AI 导师在线</span>
    </div>
    """,
    unsafe_allow_html=True,
)

action_left, action_right = st.columns([4, 1])
with action_left:
    st.caption("支持上下文连续对话 · 回答优先参考本地知识库")
with action_right:
    clear_chat = st.button("清空聊天", use_container_width=True)
if clear_chat:
    st.session_state.pop("messages", None)
    st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "### 你好，我是你的 AI 围棋导师。\n\n"
                "你可以询问：\n\n"
                "- 什么是气？\n"
                "- 如何学习布局？\n"
                "- 介绍围棋历史\n"
                "- 分析当前棋局"
            ),
        }
    ]

for message in st.session_state.messages:
    avatar = "🧑" if message["role"] == "user" else "⚫"
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])

st.caption("快速提问")
quick_columns = st.columns(4)
quick_prompts = [
    ("什么是气？", "什么是气？请用适合初学者的方式讲解。"),
    ("如何学习布局？", "初学者应该如何系统学习围棋布局？"),
    ("介绍围棋历史", "请简要介绍围棋的历史和文化。"),
    ("给我训练建议", "请为围棋初学者制定一份可执行的训练建议。"),
]
quick_question = None
for index, (label, prompt) in enumerate(quick_prompts):
    with quick_columns[index]:
        if st.button(label, key=f"quick_prompt_{index}", use_container_width=True):
            quick_question = prompt

typed_question = st.chat_input("向 AI 围棋导师提问…", key="go_ai_chat_input")
question = quick_question or typed_question

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(question)

    with st.chat_message("assistant", avatar="⚫"):
        try:
            with st.spinner("正在检索围棋知识，老师思考中…"):
                chat_service = get_chat_service()
                answer = chat_service.ask(st.session_state.messages)
        except DeepSeekServiceError as exc:
            st.error(str(exc))
        else:
            st.markdown(answer)
            st.session_state.messages.append(
                {"role": "assistant", "content": answer}
            )
