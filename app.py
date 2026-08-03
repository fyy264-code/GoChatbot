import streamlit as st

from src.components.ui import feature_card, setup_page


setup_page("首页", "⚫", active="首页")

st.markdown(
    """
    <section class="gc-hero">
      <div class="gc-eyebrow">AI 智能围棋学习助手</div>
      <h1>让每一次落子，<br>都有智能相伴</h1>
      <p>GoChatbot 以 DeepSeek 大模型为智能核心，结合本地 RAG 围棋知识库
      与交互式棋盘分析，为学习者提供从规则理解到局面判断的一站式辅导。</p>
      <div class="gc-ai-strip">
        <span class="gc-ai-pill"><b>●</b> DeepSeek 大模型</span>
        <span class="gc-ai-pill"><b>●</b> RAG 知识增强</span>
        <span class="gc-ai-pill"><b>●</b> 智能棋盘分析</span>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="gc-section-title"><small>EXPLORE</small><h2>开启你的围棋学习</h2></div>',
    unsafe_allow_html=True,
)
columns = st.columns(4)
features = [
    ("📖", "围棋知识", "从棋盘、气与提子开始，建立扎实的规则基础。", "Knowledge Base", "pages/1_围棋规则.py"),
    ("💬", "AI 老师", "围绕棋理与训练连续追问，获得耐心清晰的讲解。", "DeepSeek AI", "pages/2_AI_对话.py"),
    ("📚", "知识库", "管理本地围棋资料，让智能回答更有依据。", "RAG Retrieval", "pages/3_知识库管理.py"),
    ("🎯", "棋盘练习", "在十九路棋盘自由落子，获取 AI 局面分析。", "Interactive Board", "pages/4_棋盘练习.py"),
]
for column, (icon, title, description, tag, page) in zip(columns, features):
    with column:
        feature_card(icon, title, description, tag=tag)
        st.page_link(page, label=f"进入{title}  →", use_container_width=True)

st.markdown(
    '<div class="gc-section-title"><small>AI CAPABILITIES</small><h2>不只是回答，更理解你的围棋问题</h2></div>',
    unsafe_allow_html=True,
)
capability_columns = st.columns(3)
capabilities = [
    (
        "01",
        "问",
        "智能问答",
        "基于多轮上下文理解学习意图，围绕规则、术语、棋理和训练方法提供循序渐进的讲解。",
    ),
    (
        "02",
        "知",
        "知识增强",
        "从本地围棋资料中检索相关内容，以 RAG 技术为模型补充可靠、贴近课程内容的知识依据。",
    ),
    (
        "03",
        "弈",
        "棋局分析",
        "读取交互棋盘上的当前落子，分析局势、薄弱棋形与冲突焦点，并给出下一步建议。",
    ),
]
for column, (index, icon, title, description) in zip(
    capability_columns, capabilities
):
    with column:
        st.markdown(
            f"""
            <div class="gc-capability" data-index="{index}">
              <div class="gc-capability-icon">{icon}</div>
              <h3>{title}</h3>
              <p>{description}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown(
    '<div class="gc-section-title"><small>LEGACY</small><h2>千年棋道，持续演进</h2></div>',
    unsafe_allow_html=True,
)

history = [
    ("起源", "围棋起源于中国，拥有数千年的历史，是传统文化的重要组成部分。"),
    ("传播", "围棋逐渐传播到朝鲜半岛、日本及世界各地，形成了不同的棋坛传统。"),
    ("职业化", "近现代建立了职业棋手制度和国际赛事，围棋竞技体系不断完善。"),
    ("人工智能时代", "围棋 AI 的突破推动了棋艺研究，也让更多人以新方式学习围棋。"),
]

history_columns = st.columns(4)
for column, (stage, description) in zip(history_columns, history):
    with column:
        st.markdown(
            f'<div class="gc-history"><strong>{stage}</strong><span>{description}</span></div>',
            unsafe_allow_html=True,
        )
