"""AI 棋手实力对比分析页面。"""

from __future__ import annotations

import hashlib

import altair as alt
import pandas as pd
import streamlit as st

from src.components.ui import setup_page
from src.config import settings
from src.services.chat_service import get_deepseek_teacher
from src.services.service_errors import DeepSeekServiceError
from utils.katago_analyzer import KataGoAnalyzer, KataGoError
from utils.player_rating import PlayerRating, calculate_rating, predict_match
from utils.report_generator import (
    PlayerProfile,
    RepresentativeGame,
    build_player_profile,
    full_report_prompt,
    select_representative_game,
    training_advice_prompt,
)
from utils.sgf_analyzer import PlayerAnalysis, analyze_player_games


@st.cache_data(show_spinner=False)
def _analyze(contents: tuple[bytes, ...]) -> tuple[PlayerAnalysis, PlayerRating]:
    analysis = analyze_player_games(contents)
    return analysis, calculate_rating(analysis)


@st.cache_data(show_spinner=False)
def _analyze_with_katago(
    contents_a: tuple[bytes, ...],
    contents_b: tuple[bytes, ...],
    executable: str,
    model: str,
    config: str,
    max_visits: int,
    timeout_seconds: float,
) -> tuple[PlayerAnalysis, PlayerRating, PlayerAnalysis, PlayerRating]:
    """用同一个 KataGo 进程完成两组棋谱的逐手分析。"""

    with KataGoAnalyzer(
        executable,
        model,
        config,
        max_visits=max_visits,
        timeout_seconds=timeout_seconds,
    ) as engine:
        analysis_a = analyze_player_games(contents_a, engine=engine)
        analysis_b = analyze_player_games(contents_b, engine=engine)
    return (
        analysis_a,
        calculate_rating(analysis_a),
        analysis_b,
        calculate_rating(analysis_b),
    )


def _digest(groups: list[list[bytes]]) -> str:
    digest = hashlib.sha256()
    for group in groups:
        for content in group:
            digest.update(len(content).to_bytes(8, "big"))
            digest.update(content)
    return digest.hexdigest()


@st.cache_data(show_spinner=False)
def _representative(
    filenames: tuple[str, ...],
    contents: tuple[bytes, ...],
    player_name: str,
    average_moves: float,
    overall_rating: float,
) -> RepresentativeGame:
    return select_representative_game(
        filenames,
        contents,
        player_name,
        average_moves,
        overall_rating,
    )


def _summary(label: str, analysis: PlayerAnalysis, rating: PlayerRating) -> None:
    st.subheader(f"{label} · {analysis.player_name}")
    left, right = st.columns(2)
    left.metric("棋谱数量", f"{analysis.game_count} 局")
    right.metric("平均手数", f"{analysis.average_moves:.1f} 手")
    left.metric(
        "胜率",
        f"{analysis.win_rate * 100:.1f}%" if analysis.decided_games else "暂无结果",
        help=f"按含有效 RE 结果的 {analysis.decided_games} 局计算",
    )
    right.metric(
        (
            "棋局质量评分（KataGo）"
            if rating.engine_based
            else "棋局质量评分（启发式模型）"
        ),
        f"{rating.overall:.1f} / 100",
        help="KataGo 逐手评价。" if rating.engine_based else "SGF 统计启发式评价。",
    )


def _profile_card(
    label: str,
    analysis: PlayerAnalysis,
    rating: PlayerRating,
    profile: PlayerProfile,
) -> None:
    with st.container(border=True):
        st.markdown(f"### {label}")
        st.caption(analysis.player_name)
        score, style = st.columns(2)
        score.metric("综合棋力评分", f"{rating.overall:.1f} / 100")
        style.metric("棋风类型", profile.style)
        st.markdown(f"**核心优势：** {profile.strength}")
        st.markdown(f"**主要弱点：** {profile.weakness}")


def _representative_card(label: str, game: RepresentativeGame) -> None:
    with st.container(border=True):
        st.markdown(f"#### {label}代表棋局")
        st.markdown(f"**棋谱名称：** `{game.filename}`")
        info = st.columns(2)
        info[0].metric("手数", f"{game.move_count} 手")
        info[1].metric("胜负", game.result)
        st.markdown(f"**AI总结：** {game.summary}")


def _ratings(label: str, rating: PlayerRating) -> None:
    st.markdown(f"#### {label}")
    columns = st.columns(4)
    columns[0].metric("布局评分", f"{rating.opening:.1f} / 100")
    columns[1].metric("中盘评分", f"{rating.middlegame:.1f} / 100")
    columns[2].metric("官子评分", f"{rating.endgame:.1f} / 100")
    columns[3].metric("综合棋力", f"{rating.overall:.1f} / 100")


def _chart_data(a: PlayerRating, b: PlayerRating) -> pd.DataFrame:
    labels = (("布局", "opening"), ("中盘", "middlegame"), ("官子", "endgame"), ("综合能力", "overall"))
    return pd.DataFrame(
        [
            {"阶段": stage, "棋手": player, "评分": getattr(rating, field), "顺序": order}
            for order, (stage, field) in enumerate(labels)
            for player, rating in (("棋手A", a), ("棋手B", b))
        ]
    )


def _radar_chart(data: pd.DataFrame) -> alt.Chart:
    return (
        alt.Chart(data)
        .mark_line(point=True, strokeWidth=3, interpolate="linear-closed")
        .encode(
            theta=alt.Theta("阶段:N", sort=["布局", "中盘", "官子", "综合能力"]),
            radius=alt.Radius("评分:Q", scale=alt.Scale(domain=[0, 100])),
            color=alt.Color("棋手:N", scale=alt.Scale(range=["#a47a2c", "#3f6254"])),
            order=alt.Order("顺序:O"),
            tooltip=["棋手:N", "阶段:N", alt.Tooltip("评分:Q", format=".1f")],
        )
        .properties(height=380)
    )


def _bar_chart(data: pd.DataFrame) -> alt.Chart:
    return (
        alt.Chart(data)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("阶段:N", sort=["布局", "中盘", "官子", "综合能力"]),
            y=alt.Y("评分:Q", scale=alt.Scale(domain=[0, 100])),
            xOffset="棋手:N",
            color=alt.Color("棋手:N", scale=alt.Scale(range=["#a47a2c", "#3f6254"])),
            tooltip=["棋手:N", "阶段:N", alt.Tooltip("评分:Q", format=".1f")],
        )
        .properties(height=380)
    )


def _stage_trend_chart(a: PlayerRating, b: PlayerRating) -> alt.Chart:
    data = pd.DataFrame(
        [
            {"棋局阶段": stage, "棋手": player, "阶段评分": getattr(rating, field), "顺序": order}
            for order, (stage, field) in enumerate(
                (("布局", "opening"), ("中盘", "middlegame"), ("官子", "endgame"))
            )
            for player, rating in (("棋手A", a), ("棋手B", b))
        ]
    )
    return (
        alt.Chart(data)
        .mark_line(point=True, strokeWidth=3)
        .encode(
            x=alt.X("棋局阶段:N", sort=["布局", "中盘", "官子"], title="棋局阶段"),
            y=alt.Y("阶段评分:Q", scale=alt.Scale(domain=[0, 100]), title="阶段评分"),
            color=alt.Color("棋手:N", scale=alt.Scale(range=["#a47a2c", "#3f6254"])),
            order=alt.Order("顺序:O"),
            tooltip=["棋手:N", "棋局阶段:N", alt.Tooltip("阶段评分:Q", format=".1f")],
        )
        .properties(height=360)
    )


def _winrate_data(
    a: PlayerAnalysis, b: PlayerAnalysis
) -> pd.DataFrame:
    rows = []
    for player, analysis in (("棋手A", a), ("棋手B", b)):
        for game_number, evaluation in enumerate(
            analysis.engine_evaluations, start=1
        ):
            for point in evaluation.winrate_curve:
                rows.append(
                    {
                        "手数": point.move_number,
                        "胜率": point.winrate * 100.0,
                        "棋手": player,
                        "棋局": f"{player} 第{game_number}局",
                        "领先目数": point.score_lead,
                    }
                )
    return pd.DataFrame(rows)


def _winrate_chart(data: pd.DataFrame) -> alt.Chart:
    return (
        alt.Chart(data)
        .mark_line(opacity=0.7)
        .encode(
            x=alt.X("手数:Q", title="手数"),
            y=alt.Y("胜率:Q", title="目标棋手胜率（%）", scale=alt.Scale(domain=[0, 100])),
            color=alt.Color("棋手:N", scale=alt.Scale(range=["#a47a2c", "#3f6254"])),
            detail="棋局:N",
            tooltip=[
                "棋局:N",
                "手数:Q",
                alt.Tooltip("胜率:Q", format=".1f"),
                alt.Tooltip("领先目数:Q", format=".1f"),
            ],
        )
        .properties(height=420)
    )


def _engine_metrics(label: str, rating: PlayerRating) -> None:
    st.markdown(f"#### {label} · KataGo 阶段指标")
    opening, middle, endgame = st.columns(3)
    opening.metric("前50手平均胜率损失", f"{rating.average_winrate_loss * 100:.2f}%")
    opening.metric("布局大恶手", f"{rating.blunders} 手")
    opening.metric("定式合理性", f"{rating.joseki_accuracy * 100:.1f}%")
    middle.metric("AI推荐平均差距", f"{rating.recommendation_gap:.2f}")
    middle.metric("攻防判断准确率", f"{rating.defense_accuracy * 100:.1f}%")
    middle.metric("棋手类型", rating.style)
    endgame.metric("平均官子损失", f"{rating.endgame_loss:.2f} 目")
    endgame.metric("收官准确率", f"{rating.endgame_accuracy * 100:.1f}%")


def _move_table(analysis: PlayerAnalysis) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "手数": move.move_number,
                "实战": move.actual_move,
                "AI推荐": move.best_move,
                "落子前胜率": move.winrate_before * 100.0,
                "落子后胜率": move.winrate_after * 100.0,
                "胜率损失": move.winrate_loss * 100.0,
                "目数损失": move.score_loss,
                "推荐差距": move.recommendation_gap,
            }
            for move in analysis.engine_moves
        ]
    )


def _report_prompt(
    a: PlayerAnalysis,
    rating_a: PlayerRating,
    b: PlayerAnalysis,
    rating_b: PlayerRating,
    prediction: str,
) -> str:
    source_note = (
        "数据来自 KataGo 逐手分析，可以引用胜率损失、目数损失和阶段准确率。"
        if rating_a.engine_based and rating_b.engine_based
        else "当前数据是启发式估算，不要声称分析了胜率曲线或着法损失。"
    )
    return f"""你是一名严谨的职业围棋教练。根据下列统计和评分撰写专业对比报告。
{source_note}
棋手A：{a.player_name}，{a.game_count}局，胜率{a.win_rate * 100:.1f}%，布局{rating_a.opening:.1f}，
中盘{rating_a.middlegame:.1f}，官子{rating_a.endgame:.1f}，综合{rating_a.overall:.1f}，类型{rating_a.style}；
布局大恶手{rating_a.blunders}，中盘推荐差距{rating_a.recommendation_gap:.2f}，平均官子损失{rating_a.endgame_loss:.2f}目。
棋手B：{b.player_name}，{b.game_count}局，胜率{b.win_rate * 100:.1f}%，布局{rating_b.opening:.1f}，
中盘{rating_b.middlegame:.1f}，官子{rating_b.endgame:.1f}，综合{rating_b.overall:.1f}，类型{rating_b.style}；
布局大恶手{rating_b.blunders}，中盘推荐差距{rating_b.recommendation_gap:.2f}，平均官子损失{rating_b.endgame_loss:.2f}目。
预测依据：{prediction}

严格按以下结构输出，不添加前言：
### 棋手A特点
**优势：** ...
**弱点：** ...
**棋手类型：** 攻击型/均衡型/运营型

### 棋手B特点
**优势：** ...
**弱点：** ...
**棋手类型：** 攻击型/均衡型/运营型

### 对战分析
..."""


setup_page("AI棋手对比", "⚖️", active="AI棋手对比")
st.markdown(
    """<section class="gc-training-hero">
      <div class="gc-eyebrow">AI PLAYER COMPARISON</div>
      <h1>AI棋手实力对比分析系统</h1>
      <div class="gc-training-sub">多棋谱统计 · 阶段评分 · 棋风分析 · 对战预测</div>
    </section>""",
    unsafe_allow_html=True,
)

upload_a, upload_b = st.columns(2, gap="large")
with upload_a:
    files_a = st.file_uploader("棋手A棋谱（可多选）", type=["sgf"], accept_multiple_files=True, key="player_a_sgf")
with upload_b:
    files_b = st.file_uploader("棋手B棋谱（可多选）", type=["sgf"], accept_multiple_files=True, key="player_b_sgf")

if not files_a or not files_b:
    st.info("请分别为棋手A和棋手B上传至少一份 SGF 棋谱，系统将自动开始统计分析。")
    st.stop()

contents_a = [item.getvalue() for item in files_a]
contents_b = [item.getvalue() for item in files_b]
try:
    analysis_a, rating_a = _analyze(tuple(contents_a))
    analysis_b, rating_b = _analyze(tuple(contents_b))
except ValueError as exc:
    st.error(str(exc))
    st.stop()

st.markdown("### KataGo分析结果（仅在配置真实引擎后可用）")
if settings.katago_configured:
    st.success(
        f"KataGo 已配置 · 每局面 {settings.katago_max_visits} visits。"
        "逐手分析可能需要数分钟。"
    )
    if st.button("运行 KataGo 逐手分析", type="primary", use_container_width=True):
        try:
            with st.spinner("KataGo 正在分析每一步棋，请保持页面开启……"):
                analysis_a, rating_a, analysis_b, rating_b = _analyze_with_katago(
                    tuple(contents_a),
                    tuple(contents_b),
                    settings.katago_executable,
                    settings.katago_model,
                    settings.katago_config,
                    settings.katago_max_visits,
                    settings.katago_timeout_seconds,
                )
        except KataGoError as exc:
            st.error(str(exc))
        else:
            st.session_state.katago_compare_result = (
                _digest([contents_a, contents_b]),
                analysis_a,
                rating_a,
                analysis_b,
                rating_b,
            )
            st.rerun()
    saved = st.session_state.get("katago_compare_result")
    if saved and saved[0] == _digest([contents_a, contents_b]):
        _, analysis_a, rating_a, analysis_b, rating_b = saved
else:
    st.warning(
        "未检测到KataGo引擎，当前使用基础评分模式。"
        "系统将使用基于SGF棋谱特征的启发式模型进行评估。"
    )
    with st.expander("查看 KataGo 配置方法"):
        st.code(
            "KATAGO_EXECUTABLE=<katago可执行文件的实际路径>\n"
            "KATAGO_MODEL=<模型文件的实际路径>\n"
            "KATAGO_CONFIG=<analysis配置文件的实际路径>\n"
            "KATAGO_MAX_VISITS=100",
            language="ini",
        )
        st.caption("将以上路径写入 .env 后重启 Streamlit。模型和配置文件由 KataGo 官方发布包提供。")

column_a, column_b = st.columns(2, gap="large")
with column_a:
    _summary("棋手A", analysis_a, rating_a)
with column_b:
    _summary("棋手B", analysis_b, rating_b)

profile_a = build_player_profile(rating_a)
profile_b = build_player_profile(rating_b)
st.subheader("AI棋手画像")
profile_columns = st.columns(2, gap="large")
with profile_columns[0]:
    _profile_card("棋手A", analysis_a, rating_a, profile_a)
with profile_columns[1]:
    _profile_card("棋手B", analysis_b, rating_b, profile_b)

st.divider()
st.subheader("棋力评分")
_ratings("棋手A", rating_a)
_ratings("棋手B", rating_b)
source = "KataGo 逐手分析" if rating_a.engine_based and rating_b.engine_based else "SGF 启发式估算"
st.caption(f"综合棋力 = 布局 30% + 中盘 45% + 官子 25%。当前数据源：{source}。")

if rating_a.engine_based and rating_b.engine_based:
    _engine_metrics("棋手A", rating_a)
    _engine_metrics("棋手B", rating_b)

chart_data = _chart_data(rating_a, rating_b)
radar, bars = st.columns(2, gap="large")
with radar:
    st.markdown("#### 能力雷达图")
    st.altair_chart(_radar_chart(chart_data), use_container_width=True)
with bars:
    st.markdown("#### 棋手A VS 棋手B")
    st.altair_chart(_bar_chart(chart_data), use_container_width=True)

st.markdown("#### 优势变化趋势图")
st.altair_chart(
    _stage_trend_chart(rating_a, rating_b),
    use_container_width=True,
)
st.caption("基于棋谱特征评分模型")

if rating_a.engine_based and rating_b.engine_based:
    st.markdown("#### 棋局胜率变化曲线")
    st.altair_chart(
        _winrate_chart(_winrate_data(analysis_a, analysis_b)),
        use_container_width=True,
    )
    with st.expander("查看逐手 KataGo 分析数据"):
        player_tab_a, player_tab_b = st.tabs(["棋手A", "棋手B"])
        with player_tab_a:
            st.dataframe(_move_table(analysis_a), use_container_width=True, hide_index=True)
        with player_tab_b:
            st.dataframe(_move_table(analysis_b), use_container_width=True, hide_index=True)

prediction = predict_match(rating_a, rating_b)
st.subheader("对战预测")
probabilities = st.columns(2)
probabilities[0].metric("棋手A胜率", f"{prediction.player_a_win_rate * 100:.1f}%")
probabilities[1].metric("棋手B胜率", f"{prediction.player_b_win_rate * 100:.1f}%")
st.progress(prediction.player_a_win_rate, text="棋手A预测胜率")
st.write(prediction.explanation)

representative_a = _representative(
    tuple(item.name for item in files_a),
    tuple(contents_a),
    analysis_a.player_name,
    analysis_a.average_moves,
    rating_a.overall,
)
representative_b = _representative(
    tuple(item.name for item in files_b),
    tuple(contents_b),
    analysis_b.player_name,
    analysis_b.average_moves,
    rating_b.overall,
)
st.subheader("代表棋局分析")
representative_columns = st.columns(2, gap="large")
with representative_columns[0]:
    _representative_card("棋手A", representative_a)
with representative_columns[1]:
    _representative_card("棋手B", representative_b)

fingerprint = _digest([contents_a, contents_b]) + f":engine={rating_a.engine_based}"
st.subheader("AI训练建议")
training_fingerprint = fingerprint + ":training"
if st.session_state.get("training_advice_fingerprint") != training_fingerprint:
    st.session_state.pop("training_advice", None)
    st.session_state.training_advice_fingerprint = training_fingerprint

if advice := st.session_state.get("training_advice"):
    st.markdown(advice)
elif st.button("生成AI训练建议", use_container_width=True):
    prompt = (
        training_advice_prompt(
            "棋手A", analysis_a.player_name, rating_a, profile_a
        )
        + "\n\n"
        + training_advice_prompt(
            "棋手B", analysis_b.player_name, rating_b, profile_b
        )
    )
    try:
        with st.spinner("AI 正在根据阶段评分制定训练方案……"):
            advice = get_deepseek_teacher().reply(
                [{"role": "user", "content": prompt}]
            )
    except DeepSeekServiceError as exc:
        st.error(str(exc))
    else:
        st.session_state.training_advice = advice
        st.rerun()

st.subheader("完整分析报告")
if st.session_state.get("compare_report_fingerprint") != fingerprint:
    st.session_state.pop("compare_ai_report", None)
    st.session_state.compare_report_fingerprint = fingerprint

if report := st.session_state.get("compare_ai_report"):
    st.markdown(report)
elif st.button("生成棋手分析报告", type="primary", use_container_width=True):
    try:
        with st.spinner("AI 正在生成完整棋手实力分析报告……"):
            report = get_deepseek_teacher().reply(
                [
                    {
                        "role": "user",
                        "content": full_report_prompt(
                            analysis_a.player_name,
                            analysis_a.game_count,
                            analysis_a.win_rate,
                            rating_a,
                            profile_a,
                            analysis_b.player_name,
                            analysis_b.game_count,
                            analysis_b.win_rate,
                            rating_b,
                            profile_b,
                            prediction.explanation,
                        ),
                    }
                ]
            )
    except DeepSeekServiceError as exc:
        st.error(str(exc))
    else:
        st.session_state.compare_ai_report = report
        st.rerun()

st.caption(
    "KataGo 模式按每个目标棋手实际落子计算损失；启发式模式仅用于未配置引擎时兼容运行。"
    "定式合理性为前50手低损失着法比例，不代表特定定式库命中率。"
)
