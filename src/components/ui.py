"""Shared visual system for the GoChatbot Streamlit interface."""

from __future__ import annotations

import html

import streamlit as st


GLOBAL_CSS = """
<style>
:root {
    --paper: #f7f2e8;
    --paper-deep: #eee3cf;
    --ink: #20231f;
    --ink-soft: #62645d;
    --wood: #bd8645;
    --wood-deep: #744a25;
    --gold: #a47a2c;
    --line: rgba(74, 57, 37, .14);
    --shadow: 0 14px 38px rgba(61, 46, 27, .08);
}
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 84% 4%, rgba(164,122,44,.09), transparent 22rem),
        linear-gradient(180deg, #faf7f0 0%, var(--paper) 55%, #f2eadc 100%);
    color: var(--ink);
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] {
    max-width: 1180px;
    padding-top: 1.4rem;
    padding-bottom: 4rem;
}
h1, h2, h3 { color: var(--ink); letter-spacing: -.025em; }
p, li, [data-testid="stCaptionContainer"] { line-height: 1.75; }

/* Sidebar */
[data-testid="stSidebar"] {
    background:
        linear-gradient(180deg, rgba(255,255,255,.55), rgba(239,229,210,.92)),
        repeating-linear-gradient(90deg, transparent 0 22px, rgba(116,74,37,.025) 23px);
    border-right: 1px solid var(--line);
}
[data-testid="stSidebarContent"] { padding: 1.2rem .85rem; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a {
    border-radius: 12px;
    padding: .68rem .8rem;
    transition: .18s ease;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
    background: rgba(164,122,44,.11);
    transform: translateX(3px);
}
.gc-side-brand {
    padding: .65rem .45rem 1rem;
    border-bottom: 1px solid var(--line);
    margin-bottom: .85rem;
}
.gc-side-brand strong { font-size: 1.18rem; letter-spacing: .02em; }
.gc-side-brand span, .gc-side-note { color: var(--ink-soft); font-size: .82rem; }
.gc-side-note {
    margin-top: 1.1rem;
    padding: .85rem;
    border-radius: 12px;
    background: rgba(255,255,255,.52);
    border: 1px solid var(--line);
}

/* Shared brand and page hero */
.gc-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: .65rem 0 1.25rem;
}
.gc-brand { display: flex; align-items: center; gap: .75rem; }
.gc-logo {
    width: 42px; height: 42px; border-radius: 50%;
    display: grid; place-items: center;
    background: #20231f; color: #f7f2e8;
    box-shadow: inset -5px -5px 0 rgba(255,255,255,.08), 0 6px 18px rgba(20,22,19,.16);
    font-family: Georgia, serif; font-size: 1.16rem;
}
.gc-brand-name { font-weight: 760; font-size: 1.02rem; letter-spacing: .04em; }
.gc-brand-sub { color: var(--ink-soft); font-size: .76rem; margin-top: .08rem; }
.gc-header-tag {
    color: var(--gold); border: 1px solid rgba(164,122,44,.3);
    background: rgba(255,255,255,.46); border-radius: 999px;
    padding: .38rem .72rem; font-size: .76rem;
}
.gc-hero {
    position: relative; overflow: hidden;
    padding: clamp(1.55rem, 4vw, 3.2rem);
    border: 1px solid var(--line); border-radius: 24px;
    background: rgba(255,255,255,.62);
    box-shadow: var(--shadow); margin-bottom: 1.6rem;
}
.gc-hero::after {
    content: ""; position: absolute; right: -45px; top: -55px;
    width: 210px; height: 210px; border-radius: 50%;
    border: 38px solid rgba(164,122,44,.075);
}
.gc-eyebrow { color: var(--gold); font-size: .78rem; font-weight: 700; letter-spacing: .16em; }
.gc-hero h1 { margin: .55rem 0 .65rem; font-size: clamp(2rem, 5vw, 3.65rem); line-height: 1.08; }
.gc-hero p { max-width: 690px; margin: 0; color: var(--ink-soft); font-size: 1.02rem; }
.gc-page-intro {
    padding: 1.25rem 1.45rem; margin-bottom: 1.35rem;
    border-radius: 18px; background: rgba(255,255,255,.58);
    border: 1px solid var(--line); box-shadow: 0 8px 24px rgba(61,46,27,.055);
}
.gc-page-intro h1 { margin: 0 0 .35rem; font-size: clamp(1.65rem, 4vw, 2.25rem); }
.gc-page-intro p { margin: 0; color: var(--ink-soft); }

/* Cards */
.gc-feature {
    min-height: 176px; height: 100%; box-sizing: border-box;
    padding: 1.25rem; border-radius: 18px;
    background: rgba(255,255,255,.64); border: 1px solid var(--line);
    box-shadow: 0 8px 24px rgba(61,46,27,.055);
    transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease;
}
.gc-feature:hover {
    transform: translateY(-4px); border-color: rgba(164,122,44,.4);
    box-shadow: 0 16px 34px rgba(61,46,27,.11);
}
.gc-feature-icon { font-size: 1.5rem; margin-bottom: .65rem; }
.gc-feature h3 { margin: 0 0 .4rem; font-size: 1.05rem; }
.gc-feature p { margin: 0; color: var(--ink-soft); font-size: .88rem; }
.gc-tech-tag {
    display: inline-flex; align-items: center; gap: .32rem;
    margin-top: .85rem; padding: .28rem .55rem;
    color: var(--wood-deep); background: rgba(164,122,44,.09);
    border: 1px solid rgba(164,122,44,.2); border-radius: 999px;
    font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
    font-size: .68rem; letter-spacing: .025em;
}
.gc-tech-tag::before {
    content: ""; width: 5px; height: 5px; border-radius: 50%;
    background: var(--gold); box-shadow: 0 0 0 3px rgba(164,122,44,.1);
}
.gc-ai-strip {
    display: flex; flex-wrap: wrap; gap: .55rem;
    margin-top: 1.25rem;
}
.gc-ai-pill {
    display: inline-flex; align-items: center; gap: .42rem;
    padding: .42rem .68rem; border-radius: 999px;
    background: rgba(32,35,31,.055); border: 1px solid rgba(32,35,31,.09);
    color: #4b4e48; font-size: .76rem; font-weight: 650;
}
.gc-ai-pill b { color: var(--gold); font-weight: 800; }
.gc-capability {
    position: relative; overflow: hidden; height: 100%; box-sizing: border-box;
    min-height: 205px; padding: 1.35rem;
    border: 1px solid var(--line); border-radius: 18px;
    background:
        linear-gradient(145deg, rgba(255,255,255,.72), rgba(239,229,210,.42));
    box-shadow: 0 9px 26px rgba(61,46,27,.06);
}
.gc-capability::after {
    content: attr(data-index); position: absolute; right: .8rem; bottom: -.55rem;
    color: rgba(164,122,44,.075); font: 700 5.2rem/1 Georgia, serif;
}
.gc-capability-icon {
    width: 42px; height: 42px; display: grid; place-items: center;
    margin-bottom: 1rem; border-radius: 12px;
    color: #f7f2e8; background: var(--ink);
    box-shadow: 0 7px 18px rgba(32,35,31,.16);
}
.gc-capability h3 { margin: 0 0 .45rem; font-size: 1.06rem; }
.gc-capability p {
    position: relative; z-index: 1; margin: 0; max-width: 90%;
    color: var(--ink-soft); font-size: .88rem; line-height: 1.7;
}
.gc-tutor-hero {
    position: relative; overflow: hidden;
    display: grid; grid-template-columns: minmax(0, 1fr) auto;
    align-items: center; gap: 1.4rem;
    margin-bottom: 1.15rem; padding: clamp(1.45rem, 3.5vw, 2.35rem);
    border: 1px solid var(--line); border-radius: 22px;
    background:
        radial-gradient(circle at 88% 20%, rgba(164,122,44,.13), transparent 12rem),
        rgba(255,255,255,.61);
    box-shadow: var(--shadow);
}
.gc-tutor-hero h1 { margin: .42rem 0 .2rem; font-size: clamp(1.9rem, 4vw, 2.8rem); }
.gc-tutor-subtitle { color: var(--ink); font-weight: 680; font-size: 1.02rem; }
.gc-tutor-description {
    max-width: 680px; margin: .7rem 0 0; color: var(--ink-soft); font-size: .91rem;
}
.gc-tutor-mark {
    width: 92px; height: 92px; border-radius: 50%;
    display: grid; place-items: center; color: #f8f2e7; background: var(--ink);
    border: 7px solid rgba(164,122,44,.17);
    box-shadow: 0 12px 28px rgba(32,35,31,.2), inset -9px -9px rgba(255,255,255,.06);
    font: 600 1.8rem/1 Georgia, serif;
}
.gc-mini-card {
    height: 100%; box-sizing: border-box; min-height: 132px;
    padding: 1rem 1.05rem; border-radius: 15px;
    background: rgba(255,255,255,.53); border: 1px solid var(--line);
}
.gc-mini-card h3 { margin: 0 0 .35rem; font-size: .96rem; }
.gc-mini-card p { margin: 0; color: var(--ink-soft); font-size: .82rem; }
.gc-chat-heading {
    display: flex; justify-content: space-between; align-items: center;
    margin: 1.45rem 0 .7rem;
}
.gc-chat-heading strong { font-size: 1.12rem; }
.gc-online {
    color: #52634d; background: rgba(77,113,67,.08);
    border: 1px solid rgba(77,113,67,.18);
    border-radius: 999px; padding: .28rem .58rem; font-size: .72rem;
}
.gc-online::before { content:""; display:inline-block; width:6px; height:6px;
    margin-right:.35rem; border-radius:50%; background:#66835d; }
.gc-training-hero {
    margin-bottom: 1.2rem; padding: clamp(1.4rem, 3.5vw, 2.25rem);
    border-radius: 22px; border: 1px solid var(--line);
    background: linear-gradient(120deg, rgba(255,255,255,.69), rgba(239,229,210,.5));
    box-shadow: var(--shadow);
}
.gc-training-hero h1 { margin: .4rem 0 .2rem; font-size: clamp(1.9rem,4vw,2.7rem); }
.gc-training-sub { color: var(--ink-soft); font-size: .96rem; }
.gc-training-stats { display:flex; flex-wrap:wrap; gap:.65rem; margin-top:1.15rem; }
.gc-training-stat {
    min-width:128px; padding:.58rem .78rem; border-radius:11px;
    background:rgba(255,255,255,.54); border:1px solid var(--line);
}
.gc-training-stat small { display:block; color:var(--ink-soft); font-size:.69rem; }
.gc-training-stat strong { display:block; margin-top:.1rem; font-size:.9rem; }
.gc-panel {
    padding:1.15rem; border-radius:17px; border:1px solid var(--line);
    background:rgba(255,255,255,.58); box-shadow:0 9px 25px rgba(61,46,27,.055);
}
.gc-panel-title {
    display:flex; align-items:center; justify-content:space-between;
    margin:.8rem 0; padding-bottom:.7rem; border-bottom:1px solid var(--line);
}
.gc-panel-title strong { font-size:1rem; }
.gc-analysis-empty { padding:1.5rem .8rem; text-align:center; color:var(--ink-soft); }
.gc-analysis-empty span { display:block; font-size:1.7rem; margin-bottom:.5rem; }
.gc-situation {
    display:inline-block; margin-bottom:.7rem; padding:.3rem .58rem;
    color:var(--wood-deep); background:rgba(164,122,44,.1);
    border:1px solid rgba(164,122,44,.2); border-radius:999px; font-size:.72rem;
}
.gc-move-list { max-height:270px; overflow-y:auto; padding-right:.25rem; }
.gc-move-row {
    display:grid; grid-template-columns:2.7rem 1fr auto; gap:.55rem;
    align-items:center; padding:.55rem .2rem; border-bottom:1px solid var(--line);
    font-size:.82rem;
}
.gc-stone-dot {
    display:inline-block; width:12px; height:12px; margin-right:.35rem;
    border-radius:50%; vertical-align:-1px; border:1px solid rgba(0,0,0,.25);
}
.gc-stone-black { background:#20211f; }
.gc-stone-white { background:#faf8f2; }
.gc-move-position { color:var(--ink-soft); font-family:ui-monospace,monospace; }
.gc-section-title { margin: 2rem 0 1rem; }
.gc-section-title small { display:block; color:var(--gold); letter-spacing:.12em; font-weight:700; }
.gc-section-title h2 { margin:.25rem 0 0; font-size:1.45rem; }
.gc-history {
    height: 100%; padding: 1rem 1.1rem; border-left: 2px solid var(--gold);
    background: rgba(255,255,255,.38); border-radius: 0 12px 12px 0;
}
.gc-history strong { display:block; margin-bottom:.25rem; }
.gc-history span { color:var(--ink-soft); font-size:.88rem; line-height:1.65; }

/* Native controls */
.stButton > button, .stDownloadButton > button {
    border-radius: 10px; border: 1px solid rgba(116,74,37,.22);
    min-height: 2.65rem; font-weight: 650;
    transition: transform .15s ease, box-shadow .15s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    border-color: var(--gold); color: var(--wood-deep);
    transform: translateY(-1px); box-shadow: 0 7px 16px rgba(61,46,27,.1);
}
[data-testid="stMetric"] {
    background: rgba(255,255,255,.58); border: 1px solid var(--line);
    border-radius: 15px; padding: .9rem 1rem;
}
[data-testid="stFileUploaderDropzone"] {
    background: rgba(255,255,255,.48); border-color: rgba(164,122,44,.28);
    border-radius: 14px;
}
[data-testid="stChatMessage"] {
    border-radius: 16px; border: 1px solid var(--line);
    padding: .8rem 1rem; margin-bottom: .7rem;
    background: rgba(255,255,255,.63);
}
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
    background: linear-gradient(135deg, rgba(189,134,69,.16), rgba(255,255,255,.64));
}
[data-testid="stChatInput"] {
    border: 1px solid rgba(164,122,44,.28); border-radius: 14px;
    background: rgba(255,255,255,.82);
}
hr { border-color: var(--line) !important; }
@media (max-width: 700px) {
    [data-testid="stMainBlockContainer"] { padding-top: .65rem; }
    .gc-header-tag { display:none; }
    .gc-hero { border-radius: 18px; }
    .gc-tutor-hero { grid-template-columns: 1fr; }
    .gc-tutor-mark { display: none; }
}
</style>
"""


def setup_page(title: str, icon: str, *, active: str) -> None:
    """Configure and decorate a page with the shared brand and sidebar."""

    st.set_page_config(
        page_title=f"{title} | GoChatbot",
        page_icon=icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)
    st.markdown(
        """
        <div class="gc-header">
          <div class="gc-brand">
            <div class="gc-logo">弈</div>
            <div>
              <div class="gc-brand-name">GoChatbot</div>
              <div class="gc-brand-sub">围棋知识与智能学习平台</div>
            </div>
          </div>
          <div class="gc-header-tag">AI × 围棋文化</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _sidebar(active)


def _sidebar(active: str) -> None:
    with st.sidebar:
        st.markdown(
            """
            <div class="gc-side-brand">
              <strong>● GoChatbot</strong><br>
              <span>从规则入门，到棋局思考</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption("学习导航")
        st.page_link("app.py", label="首页", icon="🏠")
        st.page_link("pages/1_围棋规则.py", label="围棋知识", icon="📖")
        st.page_link("pages/2_AI_对话.py", label="AI 老师", icon="💬")
        st.page_link("pages/3_知识库管理.py", label="知识库", icon="📚")
        st.page_link("pages/4_棋盘练习.py", label="棋盘练习", icon="🎯")
        st.page_link("pages/5_棋谱分析.py", label="棋谱分析", icon="♟️")
        st.page_link("pages/6_术语百科.py", label="术语百科", icon="📚")
        st.page_link("pages/ai_player_compare.py", label="AI棋手对比", icon="⚖️")
        hints = {
            "首页": "浏览平台能力，选择适合你的学习入口。",
            "围棋知识": "掌握气、提子、劫与终局等基础规则。",
            "AI 老师": "连续追问围棋知识，获得个性化讲解。",
            "知识库": "维护本地资料，为 AI 回答提供检索依据。",
            "棋盘练习": "自由摆棋，并让 AI 分析当前局面。",
            "棋谱分析": "上传 SGF 棋谱，逐手回放并进行 AI 复盘。",
            "术语百科": "按主题查阅围棋术语，并获得 AI 深入讲解。",
            "AI棋手对比": "上传两组 SGF 棋谱，对比阶段棋力、棋风与预测胜率。",
        }
        st.markdown(
            f'<div class="gc-side-note"><b>当前：{html.escape(active)}</b><br>'
            f'{html.escape(hints[active])}</div>',
            unsafe_allow_html=True,
        )


def page_intro(title: str, description: str, *, eyebrow: str = "GO LEARNING") -> None:
    st.markdown(
        f"""
        <section class="gc-page-intro">
          <div class="gc-eyebrow">{html.escape(eyebrow)}</div>
          <h1>{html.escape(title)}</h1>
          <p>{html.escape(description)}</p>
        </section>
        """,
        unsafe_allow_html=True,
    )


def feature_card(
    icon: str,
    title: str,
    description: str,
    *,
    tag: str | None = None,
) -> None:
    tag_markup = (
        f'<div class="gc-tech-tag">{html.escape(tag)}</div>' if tag else ""
    )
    st.markdown(
        f"""
        <div class="gc-feature">
          <div class="gc-feature-icon">{html.escape(icon)}</div>
          <h3>{html.escape(title)}</h3>
          <p>{html.escape(description)}</p>
          {tag_markup}
        </div>
        """,
        unsafe_allow_html=True,
    )
