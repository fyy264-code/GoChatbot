"""KataGo Analysis Engine 的 JSONL 进程适配器。

这是为真实围棋引擎保留的扩展接口。当前支持 KataGo JSONL 协议；未配置
可执行文件、模型或配置文件时，上层页面会回退到 SGF 启发式评分。
"""

from __future__ import annotations

import json
import queue
import re
import subprocess
import threading
import uuid
from pathlib import Path
from typing import Any

from sgfmill import common, sgf

from utils.sgf_analyzer import (
    EngineGameEvaluation,
    MoveEvaluation,
    WinratePoint,
)


class KataGoError(RuntimeError):
    """KataGo 配置、启动或分析失败。"""


class KataGoAnalyzer:
    """复用一个 KataGo 子进程分析多局棋。"""

    def __init__(
        self,
        executable: str,
        model: str,
        config: str,
        *,
        max_visits: int = 100,
        timeout_seconds: float = 300.0,
    ) -> None:
        self.executable = str(Path(executable).expanduser())
        self.model = str(Path(model).expanduser())
        self.config = str(Path(config).expanduser())
        self.max_visits = max(1, max_visits)
        self.timeout_seconds = timeout_seconds
        self._validate_paths()
        self._report_perspective = self._read_report_perspective()
        self._responses: queue.Queue[dict[str, Any]] = queue.Queue()
        self._stderr_lines: list[str] = []
        try:
            self._process = subprocess.Popen(
                [
                    self.executable,
                    "analysis",
                    "-model",
                    self.model,
                    "-config",
                    self.config,
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError as exc:
            raise KataGoError(f"无法启动 KataGo：{exc}") from exc
        threading.Thread(target=self._read_stdout, daemon=True).start()
        threading.Thread(target=self._read_stderr, daemon=True).start()

    def _validate_paths(self) -> None:
        labels = (
            ("KataGo 可执行文件", self.executable),
            ("KataGo 模型", self.model),
            ("KataGo 配置", self.config),
        )
        missing = [f"{label}：{path}" for label, path in labels if not Path(path).is_file()]
        if missing:
            raise KataGoError(
                "未检测到KataGo引擎，当前使用基础评分模式。请检查以下可选配置：\n"
                + "\n".join(missing)
            )

    def _read_report_perspective(self) -> str:
        """读取分析配置的胜率报告视角，官方默认通常为当前行棋方。"""

        try:
            content = Path(self.config).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return "SIDETOMOVE"
        matches = re.findall(
            r"(?im)^\s*reportAnalysisWinratesAs\s*=\s*"
            r"(BLACK|WHITE|SIDETOMOVE)\s*(?:#.*)?$",
            content,
        )
        return matches[-1].upper() if matches else "SIDETOMOVE"

    def _read_stdout(self) -> None:
        assert self._process.stdout is not None
        for line in self._process.stdout:
            try:
                self._responses.put(json.loads(line))
            except json.JSONDecodeError:
                continue

    def _read_stderr(self) -> None:
        assert self._process.stderr is not None
        for line in self._process.stderr:
            self._stderr_lines.append(line.strip())
            del self._stderr_lines[:-30]

    @staticmethod
    def _property(root: object, name: str, default: str) -> str:
        try:
            return str(root.get(name)).strip()  # type: ignore[attr-defined]
        except (KeyError, ValueError):
            return default

    def _perspective(
        self,
        value: float,
        player_color: str,
        current_player: str,
        *,
        score: bool = False,
    ) -> float:
        """从配置的报告视角转换成目标棋手视角。"""

        source = self._report_perspective
        if source == "SIDETOMOVE":
            source = current_player.upper()
        source_color = source[0].lower()
        if player_color == source_color:
            return value
        return -value if score else 1.0 - value

    def _query(self, content: bytes) -> tuple[list[tuple[str, str]], dict[int, dict[str, Any]]]:
        try:
            game = sgf.Sgf_game.from_bytes(content)
            root = game.get_root()
            board_size = game.get_size()
            black_setup, white_setup, _ = root.get_setup_stones()
            initial_stones = [
                *[["B", common.format_vertex(point)] for point in sorted(black_setup)],
                *[["W", common.format_vertex(point)] for point in sorted(white_setup)],
            ]
            moves = [
                (color.upper(), common.format_vertex(point))
                for node in game.get_main_sequence()
                for color, point in [node.get_move()]
                if color is not None
            ]
            komi = float(game.get_komi() or 7.5)
        except Exception as exc:
            raise KataGoError("无法为 KataGo 构造棋谱查询。") from exc

        query_id = uuid.uuid4().hex
        payload = {
            "id": query_id,
            "moves": moves,
            "initialStones": initial_stones,
            "rules": self._property(root, "RU", "chinese").lower(),
            "komi": komi,
            "boardXSize": board_size,
            "boardYSize": board_size,
            "analyzeTurns": list(range(len(moves) + 1)),
            "maxVisits": self.max_visits,
            "analysisPVLen": 5,
        }
        if self._process.poll() is not None or self._process.stdin is None:
            raise KataGoError("KataGo 进程已退出：" + "；".join(self._stderr_lines[-5:]))
        self._process.stdin.write(json.dumps(payload, separators=(",", ":")) + "\n")
        self._process.stdin.flush()

        results: dict[int, dict[str, Any]] = {}
        while len(results) < len(moves) + 1:
            try:
                response = self._responses.get(timeout=self.timeout_seconds)
            except queue.Empty as exc:
                raise KataGoError(
                    f"KataGo 分析超时（{self.timeout_seconds:.0f} 秒）。"
                    "可降低 KATAGO_MAX_VISITS 或减少棋谱数量。"
                ) from exc
            if response.get("id") != query_id:
                continue
            if error := response.get("error"):
                raise KataGoError(f"KataGo 分析失败：{error}")
            if response.get("warning"):
                continue
            if response.get("isDuringSearch", False):
                continue
            results[int(response["turnNumber"])] = response
        return moves, results

    def analyze(self, sgf_content: bytes, player_color: str) -> EngineGameEvaluation:
        moves, turns = self._query(sgf_content)
        curve: list[WinratePoint] = []
        for turn in range(len(moves) + 1):
            root = turns[turn]["rootInfo"]
            curve.append(
                WinratePoint(
                    move_number=turn,
                    winrate=self._perspective(
                        float(root["winrate"]), player_color, str(root["currentPlayer"])
                    ),
                    score_lead=self._perspective(
                        float(root["scoreLead"]),
                        player_color,
                        str(root["currentPlayer"]),
                        score=True,
                    ),
                )
            )

        evaluations: list[MoveEvaluation] = []
        for index, (color, actual_move) in enumerate(moves):
            if color.lower() != player_color:
                continue
            before = turns[index]
            after_root = turns[index + 1]["rootInfo"]
            candidates = before.get("moveInfos") or []
            best = min(candidates, key=lambda item: item.get("order", 9999)) if candidates else {}
            actual = next(
                (
                    item
                    for item in candidates
                    if str(item.get("move", "")).casefold()
                    == actual_move.casefold()
                ),
                {},
            )
            root_before = before["rootInfo"]
            best_winrate = self._perspective(
                float(best.get("winrate", root_before["winrate"])),
                player_color,
                str(root_before["currentPlayer"]),
            )
            after_winrate = self._perspective(
                float(actual.get("winrate", after_root["winrate"])),
                player_color,
                str(root_before["currentPlayer"])
                if actual
                else str(after_root["currentPlayer"]),
            )
            best_score = self._perspective(
                float(best.get("scoreLead", root_before["scoreLead"])),
                player_color,
                str(root_before["currentPlayer"]),
                score=True,
            )
            after_score = self._perspective(
                float(actual.get("scoreLead", after_root["scoreLead"])),
                player_color,
                str(root_before["currentPlayer"])
                if actual
                else str(after_root["currentPlayer"]),
                score=True,
            )
            winrate_loss = max(0.0, best_winrate - after_winrate)
            score_loss = max(0.0, best_score - after_score)
            evaluations.append(
                MoveEvaluation(
                    move_number=index + 1,
                    player=color,
                    actual_move=actual_move,
                    best_move=str(best.get("move", "未知")),
                    winrate_before=self._perspective(
                        float(root_before["winrate"]),
                        player_color,
                        str(root_before["currentPlayer"]),
                    ),
                    winrate_after=after_winrate,
                    winrate_loss=winrate_loss,
                    score_lead_before=self._perspective(
                        float(root_before["scoreLead"]),
                        player_color,
                        str(root_before["currentPlayer"]),
                        score=True,
                    ),
                    score_lead_after=after_score,
                    score_loss=score_loss,
                    recommendation_gap=winrate_loss * 100.0 + min(score_loss, 15.0),
                )
            )

        from utils.player_rating import rate_engine_moves

        opening, middlegame, endgame = rate_engine_moves(tuple(evaluations))
        overall = opening * 0.30 + middlegame * 0.45 + endgame * 0.25
        return EngineGameEvaluation(
            opening=opening,
            middlegame=middlegame,
            endgame=endgame,
            overall=overall,
            moves=tuple(evaluations),
            winrate_curve=tuple(curve),
        )

    def close(self) -> None:
        if self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()

    def __enter__(self) -> "KataGoAnalyzer":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
