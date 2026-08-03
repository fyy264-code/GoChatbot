"""A fast, bidirectional Go board component."""

from collections.abc import Callable
from typing import Any

import streamlit as st


BOARD_HTML = """
<div class="go-board-shell">
  <svg class="go-board" role="img" aria-label="19路围棋棋盘"></svg>
</div>
"""

BOARD_CSS = """
.go-board-shell {
    width: min(100%, 760px);
    margin: .4rem auto 1rem;
    padding: clamp(10px, 2vw, 19px);
    border-radius: 18px;
    background:
      linear-gradient(90deg, rgba(255,255,255,.05), transparent 30%, rgba(0,0,0,.06)),
      #704621;
    border: 1px solid rgba(54, 31, 13, .48);
    box-shadow: 0 18px 42px rgba(30, 20, 10, .22), inset 0 1px rgba(255,255,255,.16);
    box-sizing: border-box;
}
.go-board {
    display: block;
    width: 100%;
    height: auto;
    background: #d8a05a;
    border-radius: 7px;
    touch-action: manipulation;
    user-select: none;
}
.go-hit-point {
    cursor: pointer;
    fill: transparent;
    transition: fill .1s ease;
}
.go-hit-point:hover {
    fill: rgba(255, 255, 255, .32);
    stroke: rgba(74, 43, 17, .55);
    stroke-width: 1;
}
"""

BOARD_JS = """
export default function(component) {
    const {data, parentElement, setTriggerValue} = component;
    const svg = parentElement.querySelector(".go-board");
    const size = 19;
    const padding = 46;
    const spacing = 36;
    const canvasSize = spacing * (size - 1) + padding * 2;
    const ns = "http://www.w3.org/2000/svg";
    let board = data.board.map(row => row.slice());
    let player = data.player;

    const node = (name, attrs = {}) => {
        const element = document.createElementNS(ns, name);
        Object.entries(attrs).forEach(([key, value]) => element.setAttribute(key, value));
        return element;
    };

    const addStone = (row, column, color) => {
        const stone = node("circle", {
            cx: padding + column * spacing,
            cy: padding + row * spacing,
            r: 15.8,
            fill: color === 1 ? "url(#blackStone)" : "url(#whiteStone)",
            stroke: color === 1 ? "#080808" : "#aaa9a3",
            "stroke-width": 1,
            filter: "url(#stoneShadow)",
        });
        const title = node("title");
        title.textContent = `${color === 1 ? "黑棋" : "白棋"}，第 ${row + 1} 行，第 ${column + 1} 列`;
        stone.appendChild(title);
        svg.appendChild(stone);
    };

    svg.replaceChildren();
    svg.setAttribute("viewBox", `0 0 ${canvasSize} ${canvasSize}`);

    const defs = node("defs");
    defs.innerHTML = `
      <radialGradient id="blackStone" cx="35%" cy="28%" r="70%">
        <stop offset="0%" stop-color="#555"/><stop offset="42%" stop-color="#171717"/>
        <stop offset="100%" stop-color="#030303"/>
      </radialGradient>
      <radialGradient id="whiteStone" cx="35%" cy="25%" r="75%">
        <stop offset="0%" stop-color="#fff"/><stop offset="72%" stop-color="#f3f3f0"/>
        <stop offset="100%" stop-color="#c9c9c5"/>
      </radialGradient>
      <filter id="stoneShadow" x="-30%" y="-30%" width="170%" height="180%">
        <feDropShadow dx="1.5" dy="2.5" stdDeviation="2" flood-opacity=".42"/>
      </filter>`;
    svg.appendChild(defs);
    svg.appendChild(node("rect", {
        x: 1, y: 1, width: canvasSize - 2, height: canvasSize - 2,
        rx: 5, fill: "#d9a45d", stroke: "#9b682d", "stroke-width": 2,
    }));

    const first = padding;
    const last = padding + spacing * (size - 1);
    for (let index = 0; index < size; index++) {
        const position = padding + index * spacing;
        const topLabel = node("text", {
            x: position, y: 22, "text-anchor": "middle",
            fill: "#5a3719", "font-size": 12, "font-weight": 600,
        });
        topLabel.textContent = `${index + 1}`;
        svg.appendChild(topLabel);
        const leftLabel = node("text", {
            x: 21, y: position + 4, "text-anchor": "middle",
            fill: "#5a3719", "font-size": 12, "font-weight": 600,
        });
        leftLabel.textContent = `${index + 1}`;
        svg.appendChild(leftLabel);
        svg.appendChild(node("line", {
            x1: first, y1: position, x2: last, y2: position,
            stroke: "#3f2a17", "stroke-width": 1.35,
        }));
        svg.appendChild(node("line", {
            x1: position, y1: first, x2: position, y2: last,
            stroke: "#3f2a17", "stroke-width": 1.35,
        }));
    }

    for (const row of [3, 9, 15]) {
        for (const column of [3, 9, 15]) {
            svg.appendChild(node("circle", {
                cx: padding + column * spacing,
                cy: padding + row * spacing,
                r: 4.6,
                fill: "#2b1b0e",
            }));
        }
    }

    for (let row = 0; row < size; row++) {
        for (let column = 0; column < size; column++) {
            if (board[row][column] !== 0) {
                addStone(row, column, board[row][column]);
                continue;
            }
            if (!data.interactive) continue;
            const hitPoint = node("circle", {
                class: "go-hit-point",
                cx: padding + column * spacing,
                cy: padding + row * spacing,
                r: 16,
                tabindex: 0,
                role: "button",
                "aria-label": `在第 ${row + 1} 行，第 ${column + 1} 列落子`,
            });
            const play = () => {
                if (board[row][column] !== 0) return;
                const color = player;
                board[row][column] = color;
                player = color === 1 ? 2 : 1;
                hitPoint.remove();
                addStone(row, column, color);
                setTriggerValue("move", {
                    row,
                    column,
                    nonce: `${Date.now()}-${Math.random()}`,
                });
            };
            hitPoint.addEventListener("click", play);
            hitPoint.addEventListener("keydown", event => {
                if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    play();
                }
            });
            svg.appendChild(hitPoint);
        }
    }
    if (data.lastMove) {
        const marker = node("circle", {
            cx: padding + data.lastMove.column * spacing,
            cy: padding + data.lastMove.row * spacing,
            r: 5.2, fill: "none", stroke: "#c79a3b", "stroke-width": 2.4,
            "pointer-events": "none",
        });
        svg.appendChild(marker);
    }
}
"""


_board_component = st.components.v2.component(
    "go_practice_board",
    html=BOARD_HTML,
    css=BOARD_CSS,
    js=BOARD_JS,
)


def go_board(
    board: list[list[int]],
    player: int,
    *,
    key: str,
    on_move: Callable[[], Any] | None = None,
    last_move: dict[str, int] | None = None,
    interactive: bool = True,
) -> None:
    """Render the board and notify Python after an optimistic client-side move."""

    _board_component(
        data={
            "board": board,
            "player": player,
            "lastMove": last_move,
            "interactive": interactive,
        },
        key=key,
        on_move_change=on_move,
    )
