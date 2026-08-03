import streamlit as st

from src.components.go_board import go_board
from src.components.ui import setup_page
from src.config import settings
from src.services.deepseek_service import DeepSeekGoTeacher, DeepSeekServiceError


BOARD_SIZE = 19
EMPTY = 0
BLACK = 1
WHITE = 2


def new_board() -> list[list[int]]:
    """创建一个空的 19×19 棋盘。"""

    return [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]


def reset_game() -> None:
    st.session_state.go_practice_board = new_board()
    st.session_state.go_practice_player = BLACK
    st.session_state.go_practice_moves = []
    st.session_state.pop("go_practice_last_move", None)
    st.session_state.pop("go_practice_analysis", None)


def play_stone(row: object, column: object) -> None:
    """在空交叉点落子，并切换行棋方。"""

    if not isinstance(row, int) or not isinstance(column, int):
        return
    board = st.session_state.go_practice_board
    if not (0 <= row < BOARD_SIZE and 0 <= column < BOARD_SIZE):
        return
    if board[row][column] != EMPTY:
        return

    color = st.session_state.go_practice_player
    board[row][column] = color
    st.session_state.go_practice_moves.append(
        {
            "number": len(st.session_state.go_practice_moves) + 1,
            "color": color,
            "row": row,
            "column": column,
        }
    )
    st.session_state.go_practice_last_move = {"row": row, "column": column}
    st.session_state.go_practice_player = WHITE if color == BLACK else BLACK
    st.session_state.pop("go_practice_analysis", None)


def handle_board_move() -> None:
    """Apply the move emitted by the board component before the rerun starts."""

    event = st.session_state.get("go_practice_component")
    move = getattr(event, "move", None)
    if isinstance(move, dict):
        play_stone(move.get("row"), move.get("column"))


def board_positions(board: list[list[int]], color: int) -> list[str]:
    """返回某方全部棋子的一基坐标。"""

    return [
        f"({row + 1},{column + 1})"
        for row in range(BOARD_SIZE)
        for column in range(BOARD_SIZE)
        if board[row][column] == color
    ]


def build_analysis_prompt(board: list[list[int]]) -> str:
    black_positions = board_positions(board, BLACK)
    white_positions = board_positions(board, WHITE)
    next_player = "黑棋" if st.session_state.go_practice_player == BLACK else "白棋"

    return f"""请以专业围棋老师的身份分析下面这个 19×19 围棋局面。
坐标采用（行,列），左上角为 (1,1)，当前轮到{next_player}落子。

黑棋位置：{chr(10).join(black_positions) if black_positions else "无"}

白棋位置：{chr(10).join(white_positions) if white_positions else "无"}

请清晰、简洁地分析：
1. 当前局势（布局、势力范围、薄弱棋形或冲突焦点）
2. 双方优劣
3. 推荐下一步（给出坐标并解释理由）

如果仅凭当前棋盘无法准确判断，请明确说明不确定性，不要虚构已经发生的手顺。"""


@st.cache_resource
def get_go_teacher() -> DeepSeekGoTeacher:
    """Create the API client once and reuse it across Streamlit reruns."""

    return DeepSeekGoTeacher(
        api_key=settings.deepseek_api_key,
        base_url=settings.deepseek_base_url,
        model=settings.deepseek_model,
    )


setup_page("AI 围棋训练场", "🎯", active="棋盘练习")

if "go_practice_board" not in st.session_state:
    st.session_state.go_practice_board = new_board()
if "go_practice_player" not in st.session_state:
    st.session_state.go_practice_player = BLACK
if "go_practice_moves" not in st.session_state:
    st.session_state.go_practice_moves = []

board = st.session_state.go_practice_board
stone_count = sum(cell != EMPTY for row in board for cell in row)
player_name = "黑棋" if st.session_state.go_practice_player == BLACK else "白棋"

hero_placeholder = st.empty()
training_mode = st.selectbox(
    "训练模式",
    ("自由练习", "AI 陪练", "死活训练", "布局学习"),
    key="go_practice_mode",
    label_visibility="collapsed",
)

hero_placeholder.markdown(
    f"""
    <section class="gc-training-hero">
      <div class="gc-eyebrow">AI GO TRAINING STUDIO</div>
      <h1>AI 围棋训练场</h1>
      <div class="gc-training-sub">实时落子训练 · AI 辅助分析 · 棋局复盘</div>
      <div class="gc-training-stats">
        <div class="gc-training-stat"><small>当前执子颜色</small><strong>{player_name}</strong></div>
        <div class="gc-training-stat"><small>当前手数</small><strong>第 {stone_count + 1} 手</strong></div>
        <div class="gc-training-stat"><small>训练模式</small><strong>{training_mode}</strong></div>
      </div>
    </section>
    """,
    unsafe_allow_html=True,
)

action_columns = st.columns(3)
with action_columns[0]:
    st.button("🔄 新棋局", on_click=reset_game, use_container_width=True)
with action_columns[1]:
    analyze = st.button(
        "🤖 AI 分析",
        type="primary",
        disabled=stone_count == 0,
        use_container_width=True,
    )
with action_columns[2]:
    if st.button("📖 查看棋谱", use_container_width=True):
        st.session_state.go_practice_show_moves = not st.session_state.get(
            "go_practice_show_moves", False
        )

board_column, analysis_column = st.columns([1.72, 1], gap="large")
with board_column:
    st.markdown(
        '<div class="gc-panel-title"><strong>十九路棋盘</strong>'
        '<span class="gc-tech-tag">19 × 19</span></div>',
        unsafe_allow_html=True,
    )
    go_board(
        board,
        st.session_state.go_practice_player,
        key="go_practice_component",
        on_move=handle_board_move,
        last_move=st.session_state.get("go_practice_last_move"),
    )
    st.caption("点击交叉点落子 · 坐标为（行,列），左上角是 (1,1)")

with analysis_column:
    st.markdown(
        '<div class="gc-panel-title"><strong>AI 分析面板</strong>'
        '<span class="gc-online">DeepSeek 就绪</span></div>',
        unsafe_allow_html=True,
    )
    if analysis := st.session_state.get("go_practice_analysis"):
        st.markdown(
            '<span class="gc-situation">当前局势评价</span>',
            unsafe_allow_html=True,
        )
        st.markdown(analysis)
    else:
        st.markdown(
            """
            <div class="gc-analysis-empty">
              <span>◉</span>
              <b>等待棋局分析</b>
              <p>完成落子后点击“AI 分析”，获取局势评价、推荐下一步与原因分析。</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

if analyze:
    try:
        with st.spinner("AI 围棋导师正在研判局势、寻找推荐落点……"):
            teacher = get_go_teacher()
            analysis = teacher.reply(
                [{"role": "user", "content": build_analysis_prompt(board)}]
            )
    except DeepSeekServiceError as exc:
        st.error(str(exc))
    else:
        st.session_state.go_practice_analysis = analysis
        st.rerun()

if st.session_state.get("go_practice_show_moves"):
    st.markdown("### 棋谱记录")
    moves = st.session_state.go_practice_moves
    if moves:
        move_rows = []
        for move in reversed(moves):
            color_name = "黑棋" if move["color"] == BLACK else "白棋"
            color_class = (
                "gc-stone-black" if move["color"] == BLACK else "gc-stone-white"
            )
            move_rows.append(
                f'<div class="gc-move-row"><b>#{move["number"]}</b>'
                f'<span><i class="gc-stone-dot {color_class}"></i>{color_name}</span>'
                f'<span class="gc-move-position">'
                f'({move["row"] + 1},{move["column"] + 1})</span></div>'
            )
        st.markdown(
            f'<div class="gc-panel gc-move-list">{"".join(move_rows)}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.info("棋谱尚为空，请先在棋盘上落子。")
