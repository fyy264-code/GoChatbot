"""AI棋手对比页面的产品化展示与报告提示词工具。"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import pstdev
from typing import Sequence

from utils.player_rating import PlayerRating, calculate_rating
from utils.sgf_analyzer import analyze_player_games, parse_game


@dataclass(frozen=True)
class PlayerProfile:
    """由现有阶段评分归纳出的棋手画像。"""

    style: str
    strength: str
    weakness: str


@dataclass(frozen=True)
class RepresentativeGame:
    """最接近棋手整体统计水平的一局棋。"""

    filename: str
    move_count: int
    result: str
    summary: str


_STRENGTH_TEXT = {
    "布局": "布局方向感突出，前半盘结构较稳定",
    "中盘": "中盘战斗能力强，复杂局面处理更有优势",
    "官子": "官子完成度较高，收官阶段较为稳定",
}
_WEAKNESS_TEXT = {
    "布局": "布局质量相对偏弱，需要加强开局方向选择",
    "中盘": "中盘判断相对薄弱，复杂战斗中容易失去主动",
    "官子": "官子稳定性不足，后半盘仍有提升空间",
}


def build_player_profile(rating: PlayerRating) -> PlayerProfile:
    """只使用现有评分归纳棋风，不改变底层评分模型。"""

    stages = {
        "布局": rating.opening,
        "中盘": rating.middlegame,
        "官子": rating.endgame,
    }
    strongest = max(stages, key=stages.get)  # type: ignore[arg-type]
    weakest = min(stages, key=stages.get)  # type: ignore[arg-type]
    spread = max(stages.values()) - min(stages.values())
    volatility = pstdev(stages.values())

    if rating.middlegame >= (rating.opening + rating.endgame) / 2 + 4:
        style = "攻击型"
    elif rating.opening >= rating.middlegame and volatility <= 6:
        style = "运营型"
    elif spread <= 8:
        style = "均衡型"
    else:
        style = "运营型" if rating.opening > rating.middlegame else "均衡型"

    return PlayerProfile(
        style=style,
        strength=_STRENGTH_TEXT[strongest],
        weakness=_WEAKNESS_TEXT[weakest],
    )


def select_representative_game(
    filenames: Sequence[str],
    contents: Sequence[bytes],
    player_name: str,
    average_moves: float,
    overall_rating: float,
) -> RepresentativeGame:
    """按手数和单局评分与总体水平的接近程度选择代表棋局。"""

    candidates = []
    for filename, content in zip(filenames, contents):
        features = parse_game(content, player_name)
        single_analysis = analyze_player_games([content], player_name=player_name)
        single_rating = calculate_rating(single_analysis)
        move_distance = abs(features.move_count - average_moves) / max(average_moves, 1)
        rating_distance = abs(single_rating.overall - overall_rating) / 100
        candidates.append(
            (move_distance + rating_distance, filename, features, single_rating)
        )

    _, filename, features, single_rating = min(candidates, key=lambda item: item[0])
    profile = build_player_profile(single_rating)
    result = "胜" if features.won is True else "负" if features.won is False else "结果未知"
    return RepresentativeGame(
        filename=filename,
        move_count=features.move_count,
        result=result,
        summary=(
            f"这盘棋的综合表现接近该棋手整体水平，体现了其{profile.style}特征；"
            f"{profile.strength}，同时也反映出{profile.weakness}。"
        ),
    )


def training_advice_prompt(
    label: str,
    player_name: str,
    rating: PlayerRating,
    profile: PlayerProfile,
) -> str:
    """生成要求紧扣评分数据的训练建议提示词。"""

    return f"""你是一名专业围棋训练教练。请为{label}（{player_name}）生成个性化训练建议。
已知数据：布局{rating.opening:.1f}分，中盘{rating.middlegame:.1f}分，
官子{rating.endgame:.1f}分，综合{rating.overall:.1f}分，棋风为{profile.style}。
核心优势：{profile.strength}。主要弱点：{profile.weakness}。

必须直接引用具体阶段及分数差异，不得给出“多下棋、多复盘”之类泛泛建议。
严格按以下格式输出：
### {label}训练建议
1. 加强……
2. 减少……
3. 推荐训练方向：……"""


def full_report_prompt(
    player_a_name: str,
    player_a_games: int,
    player_a_win_rate: float,
    rating_a: PlayerRating,
    profile_a: PlayerProfile,
    player_b_name: str,
    player_b_games: int,
    player_b_win_rate: float,
    rating_b: PlayerRating,
    profile_b: PlayerProfile,
    prediction: str,
) -> str:
    """生成完整棋手实力分析报告提示词。"""

    return f"""你是一名严谨的职业围棋教练。以下数据来自SGF棋谱特征评分模型，
不得暗示使用了KataGo或逐手引擎分析。

棋手A：{player_a_name}；棋谱{player_a_games}局，胜率{player_a_win_rate * 100:.1f}%；
布局{rating_a.opening:.1f}，中盘{rating_a.middlegame:.1f}，
官子{rating_a.endgame:.1f}，综合{rating_a.overall:.1f}；类型{profile_a.style}；
优势：{profile_a.strength}；不足：{profile_a.weakness}。
棋手B：{player_b_name}；棋谱{player_b_games}局，胜率{player_b_win_rate * 100:.1f}%；
布局{rating_b.opening:.1f}，中盘{rating_b.middlegame:.1f}，
官子{rating_b.endgame:.1f}，综合{rating_b.overall:.1f}；类型{profile_b.style}；
优势：{profile_b.strength}；不足：{profile_b.weakness}。
对战预测依据：{prediction}

请严格输出：
# AI棋手实力分析报告
## 1. 棋手基本信息
## 2. 综合评分
## 3. 棋风分析
## 4. 优势与不足
## 5. 训练建议
分别为两名棋手给出结合具体分数的三条建议。
## 6. 双方对比总结"""
