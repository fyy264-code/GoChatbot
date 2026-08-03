import streamlit as st

from src.components.ui import page_intro, setup_page


setup_page("围棋知识", "📖", active="围棋知识")
page_intro(
    "围棋知识",
    "从最基本的落子与气开始，逐步建立完整、准确的规则认知。",
    eyebrow="FOUNDATIONS",
)

rules = [
    (
        "01",
        "棋盘与棋子",
        "标准围棋棋盘有 19×19 个交叉点。黑方和白方各执一种颜色的棋子，"
        "棋子落在交叉点上，落子后通常不能移动。初学者也可以使用 9×9 或 13×13 棋盘。",
    ),
    ("02", "落子与气", "黑方先行，双方轮流落子。与棋子直线相邻的空点称为“气”；相连的同色棋子共享气。"),
    ("03", "提子", "当一块棋的所有气都被对方占据时，这块棋会被从棋盘上提走。"),
    (
        "04",
        "禁着与劫",
        "通常不能下出让己方棋子立即无气的棋；“劫”规则则防止双方在同一位置无限循环提子。",
    ),
    (
        "05",
        "终局与胜负",
        "当双方都认为没有有价值的落子时可以停着，随后计算双方所占地域。不同规则体系的具体计分方式略有差异。",
    ),
]

for index in range(0, len(rules), 2):
    columns = st.columns(2)
    for column, (number, title, body) in zip(columns, rules[index : index + 2]):
        with column:
            st.markdown(
                f"""
                <div class="gc-feature">
                  <div class="gc-eyebrow">{number} · RULE</div>
                  <h3>{title}</h3>
                  <p>{body}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
    st.write("")

st.info("入门提示：先理解“气”与“提子”，再通过小棋盘对局巩固规则，会更容易形成直觉。")
