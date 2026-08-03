"""Stable, pickle-friendly SGF parsing models and helpers."""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st


BLACK = 1
WHITE = 2


@dataclass(frozen=True)
class MoveRecord:
    """A single move in display-board coordinates."""

    number: int
    color: int
    row: int | None
    column: int | None


@dataclass(frozen=True)
class GameRecord:
    """The metadata and main variation extracted from an SGF file."""

    black_player: str
    white_player: str
    board_size: int
    moves: tuple[MoveRecord, ...]


def _root_text(root: object, property_name: str, fallback: str) -> str:
    try:
        value = root.get(property_name)  # type: ignore[attr-defined]
    except (KeyError, ValueError):
        return fallback
    return str(value).strip() or fallback


@st.cache_data(show_spinner=False)
def parse_sgf(content: bytes) -> GameRecord:
    """Parse the main SGF variation into a pickle-friendly game record."""

    if not content or not content.strip():
        raise ValueError("棋谱内容为空，请上传包含对局着手的 SGF 文件。")

    # Keep the optional parser import lazy so other pages do not pay its startup cost.
    from sgfmill import sgf

    try:
        game = sgf.Sgf_game.from_bytes(content)
        board_size = game.get_size()
        root = game.get_root()
        moves: list[MoveRecord] = []
        for node in game.get_main_sequence():
            color, point = node.get_move()
            if color is None:
                continue
            stone = BLACK if color == "b" else WHITE
            if point is None:
                moves.append(MoveRecord(len(moves) + 1, stone, None, None))
                continue
            sgf_row, column = point
            # sgfmill uses a bottom-left row origin; the SVG uses top-left.
            row = board_size - 1 - sgf_row
            moves.append(MoveRecord(len(moves) + 1, stone, row, column))
    except Exception as exc:
        raise ValueError("SGF 棋谱已损坏或格式不完整，请检查文件后重新上传。") from exc

    if not moves:
        raise ValueError("该 SGF 为空棋谱，未找到可回放的着手。")

    return GameRecord(
        black_player=_root_text(root, "PB", "未知棋手"),
        white_player=_root_text(root, "PW", "未知棋手"),
        board_size=board_size,
        moves=tuple(moves),
    )
