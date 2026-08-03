"""SGF game review and DeepSeek analysis page."""

from __future__ import annotations

import hashlib
import time

import streamlit as st

from src.components.go_board import go_board
from src.components.ui import setup_page
from src.services.chat_service import get_deepseek_teacher
from src.services.service_errors import DeepSeekServiceError
from utils.sgf_parser import GameRecord, parse_sgf


BOARD_SIZE = 19
EMPTY = 0
BLACK = 1
WHITE = 2


def _neighbors(row: int, column: int) -> list[tuple[int, int]]:
    return [
        (next_row, next_column)
        for next_row, next_column in (
            (row - 1, column),
            (row + 1, column),
            (row, column - 1),
            (row, column + 1),
        )
        if 0 <= next_row < BOARD_SIZE and 0 <= next_column < BOARD_SIZE
    ]


def _group(
    board: list[list[int]], row: int, column: int
) -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
    color = board[row][column]
    stones = {(row, column)}
    liberties: set[tuple[int, int]] = set()
    pending = [(row, column)]
    while pending:
        current_row, current_column = pending.pop()
        for point in _neighbors(current_row, current_column):
            value = board[point[0]][point[1]]
            if value == EMPTY:
                liberties.add(point)
            elif value == color and point not in stones:
                stones.add(point)
                pending.append(point)
    return stones, liberties


@st.cache_data(show_spinner=False)
def board_at(record: GameRecord, move_number: int) -> list[list[int]]:
    """Build a board snapshot, including ordinary captures."""

    board = [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
    for move in record.moves[:move_number]:
        if move.row is None or move.column is None:
            continue
        if board[move.row][move.column] != EMPTY:
            continue
        board[move.row][move.column] = move.color
        opponent = WHITE if move.color == BLACK else BLACK
        for neighbor in _neighbors(move.row, move.column):
            if board[neighbor[0]][neighbor[1]] != opponent:
                continue
            stones, liberties = _group(board, *neighbor)
            if not liberties:
                for stone_row, stone_column in stones:
                    board[stone_row][stone_column] = EMPTY
    return board


def analysis_prompt(
    record: GameRecord,
    move_number: int,
    board: list[list[int]],
) -> str:
    black = []
    white = []
    for row in range(BOARD_SIZE):
        for column in range(BOARD_SIZE):
            if board[row][column] == BLACK:
                black.append(f"({row + 1},{column + 1})")
            elif board[row][column] == WHITE:
                white.append(f"({row + 1},{column + 1})")

    recent = []
    for move in record.moves[max(0, move_number - 10) : move_number]:
        color = "黑" if move.color == BLACK else "白"
        position = (
            "停一手"
            if move.row is None
            else f"({move.row + 1},{move.column + 1})"
        )
        recent.append(f"第{move.number}手 {color} {position}")

    return f"""请以专业围棋导师身份复盘下面的 19×19 棋局，当前播放到第 {move_number} 手。
黑方：{record.black_player}
白方：{record.white_player}
当前黑棋：{", ".join(black) or "无"}
当前白棋：{", ".join(white) or "无"}
最近十步：
{chr(10).join(recent) or "尚未落子"}

请严格按以下四部分回答：
1. 当前局势评价
2. 关键问题手（如信息不足，请明确说明）
3. 推荐下一步（使用行列坐标）
4. 面向学习者的教学解释
不要虚构棋谱中不存在的手顺。"""


setup_page("棋谱分析", "♟️", active="棋谱分析")

st.markdown(
    """
    <section class="gc-training-hero">
      <div class="gc-eyebrow">AI GAME REVIEW</div>
      <h1>AI 围棋棋谱复盘</h1>
      <div class="gc-training-sub">上传 SGF · 逐手回放 · DeepSeek 智能讲解</div>
    </section>
    """,
    unsafe_allow_html=True,
)

uploaded_file = st.file_uploader(
    "上传 SGF 棋谱",
    type=["sgf"],
    help="支持标准 SGF 文件，当前读取主变化并在 19×19 棋盘上回放。",
)

if uploaded_file is None:
    st.markdown(
        """
        <div class="gc-analysis-empty">
          <span>♟</span><b>等待棋谱</b>
          <p>上传一份 SGF 文件，即可查看棋局信息、逐手播放并进行 AI 复盘。</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

content = uploaded_file.getvalue()
fingerprint = hashlib.sha256(content).hexdigest()

if (
    st.session_state.get("sgf_fingerprint") != fingerprint
    or not isinstance(st.session_state.get("sgf_record"), GameRecord)
):
    try:
        parsed_record = parse_sgf(content)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    if parsed_record.board_size != BOARD_SIZE:
        st.error(
            f"当前仅支持 19×19 棋谱；该文件的棋盘大小为 "
            f"{parsed_record.board_size}×{parsed_record.board_size}。"
        )
        st.stop()
    st.session_state.sgf_fingerprint = fingerprint
    st.session_state.sgf_record = parsed_record
    st.session_state.sgf_move_number = 0
    st.session_state.sgf_autoplay = False
    st.session_state.sgf_board_state = board_at(parsed_record, 0)
    st.session_state.sgf_board_move_number = 0
    st.session_state.pop("sgf_analysis", None)

record = st.session_state.get("sgf_record")
if record is None:
    # Covers sessions created before this optimized page version.
    try:
        record = parse_sgf(content)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    st.session_state.sgf_record = record
if record.board_size != BOARD_SIZE:
    st.error(
        f"当前仅支持 19×19 棋谱；该文件的棋盘大小为 "
        f"{record.board_size}×{record.board_size}。"
    )
    st.stop()

move_number = min(
    st.session_state.get("sgf_move_number", 0),
    len(record.moves),
)
st.session_state.sgf_move_number = move_number

if st.session_state.get("sgf_board_move_number") != move_number:
    st.session_state.sgf_board_state = board_at(record, move_number)
    st.session_state.sgf_board_move_number = move_number
board = st.session_state.sgf_board_state

info_columns = st.columns(3)
info_columns[0].metric("黑方", record.black_player)
info_columns[1].metric("白方", record.white_player)
info_columns[2].metric("播放进度", f"{move_number} / {len(record.moves)} 手")

controls = st.columns(4)
if controls[0].button("← 上一手", disabled=move_number == 0, use_container_width=True):
    st.session_state.sgf_move_number -= 1
    st.session_state.sgf_autoplay = False
    st.session_state.pop("sgf_analysis", None)
    st.rerun()
if controls[1].button(
    "下一手 →",
    disabled=move_number >= len(record.moves),
    use_container_width=True,
):
    st.session_state.sgf_move_number += 1
    st.session_state.sgf_autoplay = False
    st.session_state.pop("sgf_analysis", None)
    st.rerun()
autoplay_label = "⏸ 暂停播放" if st.session_state.sgf_autoplay else "▶ 自动播放"
if controls[2].button(
    autoplay_label,
    disabled=not record.moves or move_number >= len(record.moves),
    use_container_width=True,
):
    st.session_state.sgf_autoplay = not st.session_state.sgf_autoplay
    st.rerun()
analyze = controls[3].button(
    "🤖 AI 分析",
    disabled=move_number == 0,
    type="primary",
    use_container_width=True,
)

last = record.moves[move_number - 1] if move_number else None
last_move = (
    {"row": last.row, "column": last.column}
    if last and last.row is not None
    else None
)

board_column, analysis_column = st.columns([1.65, 1], gap="large")
with board_column:
    st.markdown(
        '<div class="gc-panel-title"><strong>棋谱棋盘</strong>'
        f'<span class="gc-tech-tag">第 {move_number} 手</span></div>',
        unsafe_allow_html=True,
    )
    go_board(
        board,
        BLACK,
        key="sgf_review_board",
        interactive=False,
        last_move=last_move,
    )

with analysis_column:
    st.markdown(
        '<div class="gc-panel-title"><strong>AI 复盘意见</strong>'
        '<span class="gc-online">DeepSeek</span></div>',
        unsafe_allow_html=True,
    )
    if result := st.session_state.get("sgf_analysis"):
        st.markdown(result)
    else:
        st.markdown(
            """
            <div class="gc-analysis-empty">
              <span>◎</span><b>选择局面开始分析</b>
              <p>AI 将结合当前盘面和最近十步，评价局势并给出教学建议。</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

if analyze:
    try:
        with st.spinner("DeepSeek 正在复盘当前局面……"):
            result = get_deepseek_teacher().reply(
                [
                    {
                        "role": "user",
                        "content": analysis_prompt(record, move_number, board),
                    }
                ]
            )
    except DeepSeekServiceError as exc:
        st.error(str(exc))
    else:
        st.session_state.sgf_analysis = result
        st.rerun()

with st.expander("查看最近十手", expanded=False):
    recent_moves = record.moves[max(0, move_number - 10) : move_number]
    if not recent_moves:
        st.caption("尚未播放任何着手。")
    for move in recent_moves:
        color = "黑" if move.color == BLACK else "白"
        position = (
            "停一手"
            if move.row is None
            else f"({move.row + 1},{move.column + 1})"
        )
        st.write(f"第 {move.number} 手 · {color} · {position}")

if st.session_state.sgf_autoplay:
    if move_number < len(record.moves):
        time.sleep(0.75)
        st.session_state.sgf_move_number += 1
        st.session_state.pop("sgf_analysis", None)
        st.rerun()
    else:
        st.session_state.sgf_autoplay = False
