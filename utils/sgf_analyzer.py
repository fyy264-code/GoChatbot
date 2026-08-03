"""SGF 棋谱统计与特征提取。

默认实现只依赖棋谱本身提供轻量级估算；传入 KataGo 适配器后会保存逐手
胜率、目差、AI 推荐与实战损失，并由评分模块生成真实引擎评分。
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Protocol, Sequence

from sgfmill import sgf


@dataclass(frozen=True)
class EngineGameEvaluation:
    """围棋引擎对单局棋的完整评价。"""

    opening: float
    middlegame: float
    endgame: float
    overall: float
    moves: tuple["MoveEvaluation", ...] = ()
    winrate_curve: tuple["WinratePoint", ...] = ()


@dataclass(frozen=True)
class MoveEvaluation:
    """目标棋手一手棋的引擎评价，胜率均采用目标棋手视角。"""

    move_number: int
    player: str
    actual_move: str
    best_move: str
    winrate_before: float
    winrate_after: float
    winrate_loss: float
    score_lead_before: float
    score_lead_after: float
    score_loss: float
    recommendation_gap: float


@dataclass(frozen=True)
class WinratePoint:
    """一局棋在某手后的目标棋手胜率与领先目数。"""

    move_number: int
    winrate: float
    score_lead: float


class GoEngineAnalyzer(Protocol):
    """未来扩展真实引擎的最小接口。

    当前支持 KataGo JSONL 协议，并在真实引擎不可用时保留启发式评分回退。
    """

    def analyze(self, sgf_content: bytes, player_color: str) -> EngineGameEvaluation:
        """分析一局棋中指定颜色棋手的表现。"""


@dataclass(frozen=True)
class GameFeatures:
    player_name: str
    move_count: int
    won: bool | None
    opening_corner_ratio: float
    middlegame_center_ratio: float
    endgame_edge_ratio: float
    pass_ratio: float
    engine_evaluation: EngineGameEvaluation | None = None


@dataclass(frozen=True)
class PlayerAnalysis:
    player_name: str
    game_count: int
    average_moves: float
    wins: int
    decided_games: int
    win_rate: float
    opening_corner_ratio: float
    middlegame_center_ratio: float
    endgame_edge_ratio: float
    pass_ratio: float
    engine_evaluations: tuple[EngineGameEvaluation, ...]

    @property
    def has_engine_analysis(self) -> bool:
        return bool(self.engine_evaluations)

    @property
    def engine_moves(self) -> tuple[MoveEvaluation, ...]:
        return tuple(
            move
            for evaluation in self.engine_evaluations
            for move in evaluation.moves
        )


def _property(root: object, name: str, fallback: str = "") -> str:
    try:
        value = root.get(name)  # type: ignore[attr-defined]
    except (KeyError, ValueError):
        return fallback
    return str(value).strip() or fallback


def _winner(result: str) -> str | None:
    normalized = result.strip().upper()
    if normalized.startswith("B+"):
        return "b"
    if normalized.startswith("W+"):
        return "w"
    return None


def _region_ratios(
    moves: Sequence[tuple[str, tuple[int, int] | None]], board_size: int
) -> tuple[float, float, float, float]:
    """按布局/中盘/官子切片，提取简单的落点分布特征。"""

    total = len(moves)
    if total == 0:
        return 0.5, 0.5, 0.5, 0.0

    opening_end = min(50, max(12, round(total * 0.25)))
    endgame_start = max(opening_end, round(total * 0.72))
    opening = moves[:opening_end]
    middle = moves[opening_end:endgame_start]
    endgame = moves[endgame_start:]

    def corner(point: tuple[int, int] | None) -> bool:
        if point is None:
            return False
        row, col = point
        margin = max(3, round(board_size * 0.26))
        return (
            (row < margin or row >= board_size - margin)
            and (col < margin or col >= board_size - margin)
        )

    def center(point: tuple[int, int] | None) -> bool:
        if point is None:
            return False
        row, col = point
        low, high = board_size * 0.25, board_size * 0.75
        return low <= row < high and low <= col < high

    def edge(point: tuple[int, int] | None) -> bool:
        if point is None:
            return False
        row, col = point
        margin = max(2, round(board_size * 0.18))
        return (
            row < margin
            or col < margin
            or row >= board_size - margin
            or col >= board_size - margin
        )

    def ratio(items: Sequence[tuple[str, tuple[int, int] | None]], predicate: object) -> float:
        points = [point for _, point in items if point is not None]
        if not points:
            return 0.5
        return sum(bool(predicate(point)) for point in points) / len(points)  # type: ignore[operator]

    pass_ratio = sum(point is None for _, point in moves) / total
    return ratio(opening, corner), ratio(middle, center), ratio(endgame, edge), pass_ratio


def parse_game(
    content: bytes,
    player_name: str | None = None,
    engine: GoEngineAnalyzer | None = None,
) -> GameFeatures:
    """解析单个 SGF 主变化，并提取目标棋手的统计特征。"""

    try:
        game = sgf.Sgf_game.from_bytes(content)
        root = game.get_root()
        black_name = _property(root, "PB", "未知棋手")
        white_name = _property(root, "PW", "未知棋手")
        normalized_target = (player_name or "").strip().casefold()
        if normalized_target and normalized_target == white_name.casefold():
            player_color, resolved_name = "w", white_name
        elif normalized_target and normalized_target == black_name.casefold():
            player_color, resolved_name = "b", black_name
        else:
            # 上传分组代表同一棋手；无法匹配时默认取黑方，随后由批量分析二次推断。
            player_color, resolved_name = "b", black_name

        moves: list[tuple[str, tuple[int, int] | None]] = []
        for node in game.get_main_sequence():
            color, point = node.get_move()
            if color is not None:
                moves.append((color, point))
    except Exception as exc:
        raise ValueError("无法解析 SGF 文件，请确认文件格式完整有效。") from exc

    winner = _winner(_property(root, "RE"))
    opening, middle, endgame, passes = _region_ratios(moves, game.get_size())
    evaluation = engine.analyze(content, player_color) if engine else None
    return GameFeatures(
        player_name=resolved_name,
        move_count=len(moves),
        won=None if winner is None else winner == player_color,
        opening_corner_ratio=opening,
        middlegame_center_ratio=middle,
        endgame_edge_ratio=endgame,
        pass_ratio=passes,
        engine_evaluation=evaluation,
    )


def _infer_player_name(contents: Sequence[bytes]) -> str:
    """取所有棋谱中最常出现的棋手名作为该上传分组的棋手。"""

    names: Counter[str] = Counter()
    for content in contents:
        try:
            game = sgf.Sgf_game.from_bytes(content)
            root = game.get_root()
            for key in ("PB", "PW"):
                name = _property(root, key)
                if name and name != "未知棋手":
                    names[name] += 1
        except Exception:
            continue
    return names.most_common(1)[0][0] if names else "未知棋手"


def analyze_player_games(
    contents: Sequence[bytes],
    *,
    player_name: str | None = None,
    engine: GoEngineAnalyzer | None = None,
) -> PlayerAnalysis:
    """批量分析一名棋手的棋谱。"""

    if not contents:
        raise ValueError("请至少上传一份 SGF 棋谱。")
    resolved_name = player_name or _infer_player_name(contents)
    games = [parse_game(content, resolved_name, engine) for content in contents]
    decided = [game for game in games if game.won is not None]
    wins = sum(game.won is True for game in decided)

    def average(attribute: str) -> float:
        return sum(float(getattr(game, attribute)) for game in games) / len(games)

    return PlayerAnalysis(
        player_name=resolved_name,
        game_count=len(games),
        average_moves=average("move_count"),
        wins=wins,
        decided_games=len(decided),
        win_rate=wins / len(decided) if decided else 0.0,
        opening_corner_ratio=average("opening_corner_ratio"),
        middlegame_center_ratio=average("middlegame_center_ratio"),
        endgame_edge_ratio=average("endgame_edge_ratio"),
        pass_ratio=average("pass_ratio"),
        engine_evaluations=tuple(
            game.engine_evaluation
            for game in games
            if game.engine_evaluation is not None
        ),
    )
