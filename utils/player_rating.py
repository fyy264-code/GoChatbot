"""棋力评分与对战预测模型。"""

from __future__ import annotations

import math
from dataclasses import dataclass

from utils.sgf_analyzer import MoveEvaluation, PlayerAnalysis


@dataclass(frozen=True)
class PlayerRating:
    opening: float
    middlegame: float
    endgame: float
    overall: float
    style: str
    average_winrate_loss: float = 0.0
    blunders: int = 0
    joseki_accuracy: float = 0.0
    recommendation_gap: float = 0.0
    defense_accuracy: float = 0.0
    endgame_loss: float = 0.0
    endgame_accuracy: float = 0.0
    engine_based: bool = False


@dataclass(frozen=True)
class MatchPrediction:
    player_a_win_rate: float
    player_b_win_rate: float
    explanation: str


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def _stage_moves(
    moves: tuple[MoveEvaluation, ...], start: int, end: int | None
) -> tuple[MoveEvaluation, ...]:
    return tuple(
        move
        for move in moves
        if move.move_number >= start
        and (end is None or move.move_number <= end)
    )


def _average(moves: tuple[MoveEvaluation, ...], field: str) -> float:
    if not moves:
        return 0.0
    return sum(float(getattr(move, field)) for move in moves) / len(moves)


def rate_engine_moves(
    moves: tuple[MoveEvaluation, ...],
) -> tuple[float, float, float]:
    """按逐手损失计算布局、中盘和官子评分。"""

    opening = _stage_moves(moves, 1, 50)
    middle = _stage_moves(moves, 51, 150)
    endgame = _stage_moves(moves, 151, None)

    def accurate(items: tuple[MoveEvaluation, ...], wr: float, score: float) -> float:
        if not items:
            return 0.5
        return sum(
            move.winrate_loss <= wr and move.score_loss <= score for move in items
        ) / len(items)

    opening_loss = _average(opening, "winrate_loss")
    opening_blunders = sum(
        move.winrate_loss >= 0.15 or move.score_loss >= 7.0 for move in opening
    )
    joseki_accuracy = accurate(opening, 0.04, 2.5)
    opening_score = (
        100.0
        - opening_loss * 220.0
        - opening_blunders * 4.0
        - (1.0 - joseki_accuracy) * 18.0
    )

    middle_loss = _average(middle, "winrate_loss")
    middle_gap = _average(middle, "recommendation_gap")
    defense_accuracy = accurate(middle, 0.06, 3.5)
    middle_score = (
        100.0
        - middle_loss * 190.0
        - middle_gap * 1.2
        - (1.0 - defense_accuracy) * 14.0
    )

    endgame_loss = _average(endgame, "score_loss")
    endgame_accuracy = accurate(endgame, 0.03, 1.5)
    endgame_score = (
        100.0 - endgame_loss * 5.5 - (1.0 - endgame_accuracy) * 24.0
    )
    return tuple(map(_clamp, (opening_score, middle_score, endgame_score)))  # type: ignore[return-value]


def calculate_rating(analysis: PlayerAnalysis) -> PlayerRating:
    """按 30%/45%/25% 计算阶段分和综合分。"""

    if analysis.engine_evaluations:
        moves = analysis.engine_moves
        opening, middle, endgame = rate_engine_moves(moves)
        opening_moves = _stage_moves(moves, 1, 50)
        middle_moves = _stage_moves(moves, 51, 150)
        endgame_moves = _stage_moves(moves, 151, None)
        average_winrate_loss = _average(opening_moves, "winrate_loss")
        blunders = sum(
            move.winrate_loss >= 0.15 or move.score_loss >= 7.0
            for move in opening_moves
        )
        joseki_accuracy = (
            sum(
                move.winrate_loss <= 0.04 and move.score_loss <= 2.5
                for move in opening_moves
            )
            / len(opening_moves)
            if opening_moves
            else 0.0
        )
        recommendation_gap = _average(middle_moves, "recommendation_gap")
        defense_accuracy = (
            sum(
                move.winrate_loss <= 0.06 and move.score_loss <= 3.5
                for move in middle_moves
            )
            / len(middle_moves)
            if middle_moves
            else 0.0
        )
        endgame_loss = _average(endgame_moves, "score_loss")
        endgame_accuracy = (
            sum(
                move.winrate_loss <= 0.03 and move.score_loss <= 1.5
                for move in endgame_moves
            )
            / len(endgame_moves)
            if endgame_moves
            else 0.0
        )
    else:
        # 启发式基线：胜率反映结果，落点分布反映各阶段的合理性与活跃程度。
        result_score = 45.0 + analysis.win_rate * 35.0
        opening = result_score + 24.0 * (analysis.opening_corner_ratio - 0.45)
        middle = result_score + 22.0 * (analysis.middlegame_center_ratio - 0.35)
        endgame = result_score + 20.0 * (analysis.endgame_edge_ratio - 0.55)
        endgame -= min(8.0, analysis.pass_ratio * 100.0)
        average_winrate_loss = recommendation_gap = defense_accuracy = 0.0
        joseki_accuracy = endgame_loss = endgame_accuracy = 0.0
        blunders = 0

    opening, middle, endgame = map(_clamp, (opening, middle, endgame))
    overall = opening * 0.30 + middle * 0.45 + endgame * 0.25
    if analysis.engine_evaluations and middle >= opening - 3 and recommendation_gap >= 5:
        style = "攻击型"
    elif endgame >= middle + 4 or opening >= middle + 6:
        style = "运营型"
    else:
        style = "均衡型"
    return PlayerRating(
        opening,
        middle,
        endgame,
        _clamp(overall),
        style,
        average_winrate_loss,
        blunders,
        joseki_accuracy,
        recommendation_gap,
        defense_accuracy,
        endgame_loss,
        endgame_accuracy,
        bool(analysis.engine_evaluations),
    )


def predict_match(a: PlayerRating, b: PlayerRating) -> MatchPrediction:
    """用综合分差的逻辑模型生成双方胜率，双方之和恒为 100%。"""

    probability_a = 1.0 / (1.0 + math.exp(-(a.overall - b.overall) / 10.0))
    stage_names = ("布局", "中盘", "官子")
    differences = (
        a.opening - b.opening,
        a.middlegame - b.middlegame,
        a.endgame - b.endgame,
    )
    index = max(range(3), key=lambda item: abs(differences[item]))
    leader = "棋手A" if differences[index] >= 0 else "棋手B"
    scene = {"布局": "开局方向选择", "中盘": "复杂战斗", "官子": "细微目数争夺"}[
        stage_names[index]
    ]
    explanation = (
        f"{leader}的{stage_names[index]}能力领先更明显，因此在{scene}中更占优势。"
        "预测基于上传棋谱的统计评分，不等同于正式等级分。"
    )
    return MatchPrediction(probability_a, 1.0 - probability_a, explanation)
