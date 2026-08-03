"""Interactive Go terminology encyclopedia with optional AI explanations."""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from src.components.ui import setup_page
from src.config import settings
from src.services.deepseek_service import DeepSeekGoTeacher, DeepSeekServiceError


TERMS_PATH = Path("data/go_terms.json")
CATEGORIES = ("基础规则", "棋理技巧", "战术技巧", "布局知识")


@st.cache_data
def load_terms() -> list[dict[str, str]]:
    with TERMS_PATH.open(encoding="utf-8") as source:
        data = json.load(source)
    if not isinstance(data, list):
        raise ValueError("术语数据格式不正确。")
    return data


@st.cache_resource
def get_go_teacher() -> DeepSeekGoTeacher:
    return DeepSeekGoTeacher(
        api_key=settings.deepseek_api_key,
        base_url=settings.deepseek_base_url,
        model=settings.deepseek_model,
    )


def ai_prompt(term: dict[str, str]) -> str:
    return f"""请以专业、耐心的围棋老师身份，深入解释术语“{term["name"]}”。
该术语属于“{term["category"]}”，基础定义是：{term["definition"]}

请使用清晰中文，严格按以下结构回答：
1. 深入含义
2. 实战应用
3. 常见误区
4. 学习建议

讲解应适合{term["difficulty"]}学习者；不要虚构职业棋手言论或具体棋谱。"""


setup_page("围棋术语百科", "📚", active="术语百科")

st.markdown(
    """
    <section class="gc-training-hero">
      <div class="gc-eyebrow">GO TERMINOLOGY</div>
      <h1>围棋术语百科</h1>
      <div class="gc-training-sub">系统学习围棋规则、棋理与技巧</div>
    </section>
    """,
    unsafe_allow_html=True,
)

try:
    terms = load_terms()
except (OSError, json.JSONDecodeError, ValueError) as exc:
    st.error(f"术语数据加载失败：{exc}")
    st.stop()

category = st.radio(
    "术语分类",
    CATEGORIES,
    horizontal=True,
    key="terms_category",
)
category_terms = [term for term in terms if term["category"] == category]

st.markdown(
    f'<div class="gc-section-title"><small>CATEGORY</small>'
    f'<h2>{category}</h2></div>',
    unsafe_allow_html=True,
)

term_columns = st.columns(4)
for index, term in enumerate(category_terms):
    with term_columns[index % 4]:
        if st.button(
            term["name"],
            key=f'term_{category}_{term["name"]}',
            use_container_width=True,
        ):
            st.session_state.selected_go_term = term["name"]
            st.session_state.pop("term_ai_explanation", None)

selected_name = st.session_state.get("selected_go_term")
selected = next(
    (term for term in category_terms if term["name"] == selected_name),
    category_terms[0] if category_terms else None,
)
if selected is None:
    st.info("该分类暂时没有术语。")
    st.stop()
if selected_name != selected["name"]:
    st.session_state.selected_go_term = selected["name"]
    st.session_state.pop("term_ai_explanation", None)

st.divider()
detail_column, ai_column = st.columns([1.08, 1], gap="large")
with detail_column:
    st.markdown(
        f"""
        <div class="gc-panel-title">
          <strong>{selected["name"]}</strong>
          <span class="gc-tech-tag">{selected["difficulty"]}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(f'分类 · {selected["category"]}')
    st.markdown("#### 定义")
    st.write(selected["definition"])
    st.markdown("#### 基础解释")
    st.write(selected["basic_explanation"])
    st.markdown("#### 示例说明")
    st.info(selected["example"])
    st.markdown("#### 学习建议")
    st.write(selected["study_advice"])

with ai_column:
    st.markdown(
        '<div class="gc-panel-title"><strong>AI 导师讲解</strong>'
        '<span class="gc-online">DeepSeek</span></div>',
        unsafe_allow_html=True,
    )
    explain = st.button(
        "🤖 AI 深入解释",
        type="primary",
        use_container_width=True,
    )
    if explanation := st.session_state.get("term_ai_explanation"):
        st.markdown(explanation)
    else:
        st.markdown(
            """
            <div class="gc-analysis-empty">
              <span>◉</span>
              <b>从术语到实战理解</b>
              <p>点击按钮，让 AI 围棋导师讲解深入含义、实战应用与常见误区。</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

if explain:
    try:
        with st.spinner(f'AI 导师正在深入讲解“{selected["name"]}”……'):
            explanation = get_go_teacher().reply(
                [{"role": "user", "content": ai_prompt(selected)}]
            )
    except DeepSeekServiceError as exc:
        st.error(str(exc))
    else:
        st.session_state.term_ai_explanation = explanation
        st.rerun()
