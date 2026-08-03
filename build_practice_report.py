from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import (
    WD_CELL_VERTICAL_ALIGNMENT,
    WD_ROW_HEIGHT_RULE,
    WD_TABLE_ALIGNMENT,
)
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


OUT = Path("围棋AI智能助手系统设计与实现_专业实践报告_定稿.docx")


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_border(cell, color: str = "808080", size: str = "8") -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right"):
        tag = qn(f"w:{edge}")
        element = borders.find(tag)
        if element is None:
            element = OxmlElement(f"w:{edge}")
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:color"), color)


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_cell_width(cell, width_cm: float) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(int(width_cm * 567)))
    tc_w.set(qn("w:type"), "dxa")


def font(run, name: str = "宋体", size: float = 12, bold: bool = False) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)


def add_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = " PAGE "
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.extend([fld_char1, instr_text, fld_char2])


doc = Document()
section = doc.sections[0]
section.page_width = Cm(21)
section.page_height = Cm(29.7)
section.top_margin = Cm(2.5)
section.bottom_margin = Cm(2.5)
section.left_margin = Cm(3.0)
section.right_margin = Cm(2.5)
section.header_distance = Cm(1.5)
section.footer_distance = Cm(1.5)

normal = doc.styles["Normal"]
normal.font.name = "宋体"
normal.font.size = Pt(12)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
normal.paragraph_format.first_line_indent = Cm(0.85)
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(0)
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

for style_name, size, east_asia in (
    ("Title", 22, "黑体"),
    ("Heading 1", 16, "黑体"),
    ("Heading 2", 14, "黑体"),
    ("Heading 3", 12, "黑体"),
):
    style = doc.styles[style_name]
    style.font.name = east_asia
    style.font.size = Pt(size)
    style.font.bold = True
    style.font.color.rgb = RGBColor(0, 0, 0)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    style.paragraph_format.first_line_indent = Cm(0)
    style.paragraph_format.space_before = Pt(12)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.keep_with_next = True

doc.styles["Heading 1"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.styles["Heading 1"].paragraph_format.page_break_before = True

add_page_number(section.footer.paragraphs[0])


def p(text: str = "", *, bold_prefix: str | None = None, center: bool = False):
    paragraph = doc.add_paragraph()
    if center:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Cm(0)
    if bold_prefix and text.startswith(bold_prefix):
        r1 = paragraph.add_run(bold_prefix)
        font(r1, bold=True)
        r2 = paragraph.add_run(text[len(bold_prefix) :])
        font(r2)
    else:
        run = paragraph.add_run(text)
        font(run)
    return paragraph


def bullet(text: str):
    paragraph = doc.add_paragraph(style="List Bullet")
    paragraph.paragraph_format.left_indent = Cm(0.74)
    paragraph.paragraph_format.first_line_indent = Cm(-0.42)
    paragraph.paragraph_format.line_spacing = 1.5
    font(paragraph.add_run(text))
    return paragraph


def numbered(text: str):
    paragraph = doc.add_paragraph(style="List Number")
    paragraph.paragraph_format.left_indent = Cm(0.74)
    paragraph.paragraph_format.first_line_indent = Cm(-0.42)
    paragraph.paragraph_format.line_spacing = 1.5
    font(paragraph.add_run(text))
    return paragraph


def h1(text: str):
    return doc.add_heading(text, level=1)


def h2(text: str):
    return doc.add_heading(text, level=2)


def h3(text: str):
    return doc.add_heading(text, level=3)


def caption(text: str):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(8)
    font(paragraph.add_run(text), size=10.5)


def screenshot(label: str, suggestion: str, height_cm: float = 6.2):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    row = table.rows[0]
    row.height = Cm(height_cm)
    row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
    cell = table.cell(0, 0)
    set_cell_width(cell, 15.2)
    set_cell_shading(cell, "F3F5F7")
    set_cell_border(cell, "7F8C8D", "10")
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    r1 = paragraph.add_run(f"【截图位置：{label}】\n")
    font(r1, "黑体", 12, True)
    r2 = paragraph.add_run(f"建议内容：{suggestion}\n")
    font(r2, "宋体", 10.5)
    r3 = paragraph.add_run("提交报告前请用实际运行截图替换本占位框")
    font(r3, "楷体", 10)
    caption(label)


def table(headers: list[str], rows: list[list[str]], widths: list[float]):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t.style = "Table Grid"
    hdr = t.rows[0]
    set_repeat_table_header(hdr)
    for i, value in enumerate(headers):
        set_cell_width(hdr.cells[i], widths[i])
        set_cell_shading(hdr.cells[i], "D9EAF2")
        hdr.cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        paragraph = hdr.cells[i].paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Cm(0)
        font(paragraph.add_run(value), "黑体", 10.5, True)
    for values in rows:
        row = t.add_row()
        for i, value in enumerate(values):
            set_cell_width(row.cells[i], widths[i])
            row.cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            paragraph = row.cells[i].paragraphs[0]
            paragraph.paragraph_format.first_line_indent = Cm(0)
            paragraph.paragraph_format.line_spacing = 1.25
            paragraph.alignment = (
                WD_ALIGN_PARAGRAPH.CENTER if i == 0 else WD_ALIGN_PARAGRAPH.LEFT
            )
            font(paragraph.add_run(value), size=10)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


# Cover
for _ in range(3):
    doc.add_paragraph()
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
title.paragraph_format.first_line_indent = Cm(0)
font(title.add_run("本科生专业实践报告"), "黑体", 22, True)
doc.add_paragraph()
topic = doc.add_paragraph()
topic.alignment = WD_ALIGN_PARAGRAPH.CENTER
topic.paragraph_format.first_line_indent = Cm(0)
font(topic.add_run("围棋AI智能助手系统设计与实现"), "黑体", 18, True)
for _ in range(4):
    doc.add_paragraph()
cover = table(
    ["项目", "内容"],
    [
        ["学生姓名", "________________________"],
        ["学号", "________________________"],
        ["指导教师", "________________________"],
        ["所在学院", "信息技术与人工智能学院"],
        ["专业名称", "________________________"],
        ["班级", "________________________"],
        ["完成日期", "________年____月____日"],
    ],
    [4.2, 10.6],
)
for row in cover.rows:
    row.height = Cm(1.0)
doc.add_page_break()

# Abstract
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
title.paragraph_format.first_line_indent = Cm(0)
font(title.add_run("围棋AI智能助手系统设计与实现"), "黑体", 18, True)
p(
    "摘要：针对围棋学习资料分散、专业术语理解门槛较高、传统棋谱复盘反馈不够及时等问题，"
    "本实践设计并实现了一套围棋AI智能助手系统。系统采用Python与Streamlit构建多页面Web应用，"
    "以DeepSeek大语言模型作为自然语言教学能力的主要来源，结合完全在本地运行的检索增强生成"
    "知识库，为用户提供围棋规则问答、术语讲解、交互棋盘分析和学习建议。系统使用FAISS保存"
    "知识索引，使用中文字符二元组和英文词元的哈希向量完成轻量级检索，不依赖额外的Embedding "
    "API。棋谱功能基于sgfmill解析SGF主变化，实现十九路棋盘逐手回放、普通提子与当前局面讲解。"
    "棋手对比模块能够对两组棋谱进行统计，提取落点分布、胜率和手数等特征，按照布局30%、中盘"
    "45%、官子25%的权重形成启发式评分，并给出棋风画像和对战预测。当用户另外配置KataGo可执行"
    "文件、模型及分析配置后，系统还能使用JSONL分析协议获得逐手胜率、目差、推荐手与实战损失；"
    "未配置时则明确降级为SGF启发式评分。实践结果表明，该项目已形成知识学习、AI问答、知识库"
    "管理、棋盘练习、棋谱复盘和棋手对比的一体化原型。本文同时分析了系统在完整围棋规则、语义"
    "检索质量、训练模式差异化和工程化测试方面的不足，为后续改进提供依据。",
    bold_prefix="摘要：",
)
p("关键词：围棋；大语言模型；检索增强生成；DeepSeek；FAISS；SGF；KataGo", bold_prefix="关键词：")
h1("1  引言")
h2("1.1  研究背景")
p(
    "围棋具有规则简洁、状态空间巨大和策略层次丰富等特点。初学者既需要理解气、提子、禁入点、"
    "劫等基础概念，也需要逐步掌握布局方向、中盘战斗和官子判断。传统学习方式通常依赖教材、教师"
    "讲解和人工复盘，知识来源分散，而且学习者很难在每次练习后立即获得有针对性的反馈。近年来，"
    "大语言模型在自然语言理解和生成方面表现出较强能力，围棋引擎也能够提供胜率、目差和候选着法"
    "等量化结果，将二者与本地围棋资料结合，有条件形成更加易用的智能学习工具。"
)
p(
    "本项目围绕“知识理解—交互练习—棋谱复盘—能力评估”构建功能链。系统不是职业比赛裁判软件，"
    "也不将语言模型生成的坐标等同于围棋引擎最优解；其主要定位是教学辅助原型。对于需要精确逐手"
    "计算的场景，项目保留KataGo接入能力，并在未配置真实引擎时明确展示启发式估算来源。"
)
h2("1.2  研究内容")
numbered("设计Streamlit多页面应用，建立统一导航、公共样式和会话状态管理机制。")
numbered("封装DeepSeek兼容接口，实现多轮围棋问答、术语解释、盘面讲解和报告生成。")
numbered("实现本地RAG知识库，对TXT和带文字层的PDF进行读取、切分、索引和检索。")
numbered("实现十九路交互棋盘和SGF棋谱回放，支持普通提子与最近着手标记。")
numbered("构建棋手多棋谱统计、阶段评分、棋风画像和对战预测模块。")
numbered("提供可选KataGo逐手分析适配器，并设计未配置时的功能降级路径。")
h2("1.3  本文主要工作")
p(
    "本实践的主要工作不是训练新的围棋神经网络，而是围绕现有大模型、领域资料与围棋棋谱建立可"
    "维护的应用架构。项目将界面、AI服务、知识检索和围棋分析分别组织到pages、src/services、"
    "src/components和utils目录，通过协议接口降低模块耦合；同时使用环境变量保存API与引擎路径，"
    "避免在源码中写入密钥。"
)
h2("1.4  论文结构")
p(
    "第1章说明研究背景和实践内容；第2章介绍系统采用的关键技术；第3章完成需求与总体设计；"
    "第4章说明各模块的真实实现；第5章分析知识检索、棋力评分和对战预测方法；第6章给出测试方案、"
    "案例与限制；最后总结实践成果并提出后续改进方向。"
)

h1("2  关键技术")
h2("2.1  Python与Streamlit")
p(
    "系统使用Python组织业务逻辑，界面层采用Streamlit。Streamlit能够直接将Python脚本映射为Web"
    "页面，并提供文件上传、聊天消息、指标卡、图表和多页面导航组件。项目使用Session State保存"
    "当前浏览器会话中的聊天记录、棋盘状态、SGF播放位置和分析结果；使用cache_resource缓存模型"
    "客户端和知识库对象，减少页面重新执行造成的重复初始化。"
)
h2("2.2  大语言模型与提示词")
p(
    "项目通过OpenAI Python SDK的兼容接口访问DeepSeek Chat Completions。服务端统一加入围棋教师"
    "角色指令，并仅传递user与assistant两类历史消息。不同页面分别构造结构化提示词：棋盘练习要求"
    "模型输出局势、优劣和推荐点；棋谱复盘要求结合当前盘面和最近十手解释；术语百科要求给出深入"
    "含义、实战应用、常见误区和学习建议。模型输出属于自然语言辅助意见，代码没有把它当作规则"
    "判定或真实引擎计算。"
)
h2("2.3  RAG与FAISS")
p(
    "检索增强生成先从本地资料中检索与问题相关的片段，再把这些片段作为附加上下文提交给大模型。"
    "项目支持TXT和带文字层的PDF，默认以800个字符为片段长度、120个字符为重叠量。每个片段生成"
    "1024维向量并保存到FAISS IndexFlatIP索引，元数据以JSON保存。查询时取最多三个内积得分较高"
    "且得分大于0.05的片段。该方案完全本地、部署简单，但哈希嵌入不能等同于深度语义Embedding。"
)
h2("2.4  SGF与sgfmill")
p(
    "SGF是常用的围棋棋谱交换格式。项目通过sgfmill读取棋盘大小、黑白棋手、结果和主变化着手。"
    "棋谱复盘页面将sgfmill的左下角坐标原点转换为页面棋盘所使用的左上角原点，并按播放位置重建"
    "棋盘。当前实现只读取主变化，未展示分支变化、节点注释和全部根节点属性。"
)
h2("2.5  KataGo分析接口")
p(
    "KataGo属于可选外部组件。项目的KataGoAnalyzer启动analysis子进程，以逐行JSON方式写入查询并"
    "读取结果，设置最大访问次数、主变化长度和超时时间。适配器把胜率与目差统一换算到目标棋手"
    "视角，进一步计算每手胜率损失、目数损失和推荐手差距。只有KATAGO_EXECUTABLE、KATAGO_MODEL"
    "和KATAGO_CONFIG三项均有效配置后，界面才允许启动真实逐手分析。"
)
h2("2.6  Altair与数据展示")
p(
    "棋手对比页面使用Pandas构造数据表，使用Altair绘制能力雷达图、分组柱状图、阶段趋势图以及"
    "KataGo模式下的胜率变化曲线。图表仅是现有统计与评分结果的可视化，不额外改变评分数据。"
)

h1("3  系统需求分析与总体设计")
h2("3.1  用户与使用场景")
p(
    "系统面向围棋初学者和希望进行轻量复盘的学习者。典型场景包括查询围棋概念、上传个人学习"
    "资料以增强回答、在空棋盘上摆放局面、上传SGF逐手查看，以及比较两名棋手的多局统计表现。"
    "当前项目没有注册登录与用户数据库，所有会话状态主要存在当前Streamlit浏览器会话中。"
)
h2("3.2  功能需求")
table(
    ["编号", "模块", "已实现需求"],
    [
        ["F1", "围棋知识", "展示规则、历史、入门内容和本地术语百科。"],
        ["F2", "AI导师", "多轮聊天、快速提问、清空会话、RAG上下文增强。"],
        ["F3", "知识库", "上传TXT/PDF、显示资料、全量重建FAISS索引。"],
        ["F4", "棋盘练习", "十九路交替落子、最近一手、重置、记录和文字分析。"],
        ["F5", "棋谱复盘", "SGF主变化解析、逐手/自动播放、普通提子、当前局面讲解。"],
        ["F6", "术语百科", "按分类选择术语，展示固定资料并生成AI深入解释。"],
        ["F7", "棋手对比", "多棋谱统计、阶段评分、图表、画像、预测、建议和报告。"],
        ["F8", "KataGo", "配置完整时执行逐手分析；否则回退为启发式评分。"],
    ],
    [1.3, 2.6, 11.0],
)
caption("表3.1  系统功能需求")
h2("3.3  非功能需求")
bullet("可用性：页面提供统一侧边栏导航、错误提示、空状态和操作说明。")
bullet("安全性：API Key与本地引擎路径从.env读取，不应提交到版本库。")
bullet("容错性：DeepSeek错误统一转换为中文提示；知识库加载失败时退化为空检索器。")
bullet("性能：模型客户端、知识库和SGF解析结果使用缓存；索引在本地持久化。")
bullet("可维护性：服务接口与数据类分离，KataGo通过最小分析协议接入。")
bullet("隐私性：文档读取、向量生成和FAISS检索在本机完成；模型回答仍需发送问题及检索片段至DeepSeek。")
h2("3.4  总体架构")
p(
    "系统采用模块化单体结构。表示层由app.py及pages目录构成；公共组件层负责统一页面样式和棋盘"
    "组件；服务层负责AI客户端、聊天编排、知识库和异常；领域工具层负责SGF、KataGo、评分和报告"
    "提示词；数据层保存资料、术语与索引。"
)
screenshot("图3.1  系统总体架构图", "绘制“Streamlit界面层—服务层—分析层—数据/外部服务层”的分层结构图")
h2("3.5  功能流程")
p(
    "AI问答流程为：用户提问→读取多轮消息→以最新问题检索知识库→拼接系统指令和相关片段→调用"
    "DeepSeek→显示并保存回答。棋手对比流程为：上传两组SGF→推断棋手→提取棋谱特征→启发式评分"
    "或可选KataGo评分→生成画像、图表和预测→按需调用DeepSeek生成训练建议与完整报告。"
)
screenshot("图3.2  AI问答与RAG流程图", "使用流程图展示提问、检索、上下文拼接、模型回答和会话保存")
screenshot("图3.3  棋手对比业务流程图", "使用流程图展示SGF上传、特征提取、评分、预测和报告生成")

h1("4  系统实现")
h2("4.1  开发环境与项目结构")
table(
    ["类别", "内容"],
    [
        ["开发语言", "Python 3，类型注解与dataclass"],
        ["Web框架", "Streamlit 1.60.0"],
        ["AI接口", "OpenAI SDK 2.48.0，默认DeepSeek兼容接口"],
        ["知识检索", "FAISS CPU、NumPy、PyPDF"],
        ["围棋处理", "sgfmill、自定义SVG棋盘、可选KataGo"],
        ["数据可视化", "Pandas、Altair"],
        ["配置方式", ".env环境变量与python-dotenv"],
    ],
    [3.5, 11.4],
)
caption("表4.1  主要开发技术")
p(
    "项目根目录的app.py为首页入口，pages目录保存七个功能页面；src/components保存UI与棋盘组件；"
    "src/services保存配置、AI服务和知识库；utils保存棋谱统计、KataGo、评分与报告工具；data保存"
    "知识文档和术语JSON。项目通过streamlit run app.py启动。"
)
screenshot("图4.1  项目目录结构", "IDE或文件管理器中展示app.py、pages、src、utils和data目录")
h2("4.2  首页与统一导航")
p(
    "首页使用特性卡片介绍围棋知识、AI老师、知识库和棋盘练习。setup_page函数统一设置页面标题、"
    "CSS样式和侧边栏导航，侧边栏可以进入首页、围棋知识、AI老师、知识库、棋盘练习、棋谱分析、"
    "术语百科和AI棋手对比。"
)
screenshot("图4.2  系统首页", "运行后的首页，包含功能卡片和左侧完整导航栏")
h2("4.3  AI围棋导师")
p(
    "AI导师页面将消息保存在st.session_state.messages中。初次进入时显示助手欢迎语，用户可以输入"
    "问题或选择四个快速问题。DeepSeekChatService从历史消息逆序取得最新用户问题，调用知识库"
    "search方法检索最多三个片段，再由DeepSeekGoTeacher将固定教师指令、检索上下文和多轮消息一起"
    "发送至模型。成功回答后追加到消息列表；失败时不写入伪造回答，而是展示具体错误。"
)
screenshot("图4.3  AI围棋导师对话页面", "展示一次包含用户问题、知识增强回答和快速提问按钮的真实对话")
h2("4.4  本地知识库管理")
p(
    "知识库页面统计TXT/PDF资料数量和索引状态。上传文件会使用Path.name去除路径部分，只允许规定"
    "后缀，然后保存到知识目录。用户点击“重新构建知识库”后，系统扫描全部文件、抽取文本、切分"
    "片段、生成向量并覆盖现有FAISS索引与JSON元数据。当前不支持单文件删除按钮和增量索引；同名"
    "上传文件会覆盖原文件。扫描型PDF需要预先OCR。"
)
screenshot("图4.4  知识库管理页面", "展示资料列表、知识库状态、上传控件及重新构建按钮")
h2("4.5  交互式棋盘练习")
p(
    "棋盘由Streamlit v2自定义组件渲染，组件内部使用HTML、CSS、JavaScript和SVG绘制十九路网格、"
    "星位、黑白棋子和最近一手标记。前端点击事件把行列坐标传回Python，play_stone检查坐标范围和"
    "交叉点是否为空，再完成落子和行棋方切换。页面可显示落子记录，并把黑白棋坐标及当前行棋方"
    "整理为提示词交给DeepSeek分析。"
)
p(
    "当前页面中的“自由练习、AI陪练、死活训练、布局学习”是训练模式选择界面，代码尚未按模式"
    "提供不同规则或题库；系统也没有AI自动落子、劫判断、自杀判断、终局数目、悔棋和SGF导出。"
)
screenshot("图4.5  交互棋盘练习页面", "在十九路棋盘摆放真实局面，并同时显示右侧AI分析面板")
h2("4.6  SGF棋谱复盘")
p(
    "上传文件后，系统以SHA-256摘要识别棋谱变化并缓存解析结果。parse_sgf读取黑白棋手、棋盘大小"
    "和主变化着手，仅允许十九路棋谱进入回放。board_at按指定手数重建棋盘，通过广度遍历获取棋块"
    "和气，并删除无气的相邻对方棋块，从而支持普通提子。用户可以上一手、下一手或每0.75秒自动"
    "播放。点击AI分析后，系统提交当前黑白棋坐标和最近十手，而不是调用KataGo。"
)
screenshot("图4.6  SGF棋谱复盘页面", "上传一份十九路SGF，展示棋手、进度、棋盘和复盘意见")
h2("4.7  围棋术语百科")
p(
    "术语数据来自data/go_terms.json，按基础规则、棋理技巧、战术技巧和布局知识四类展示。选中术语"
    "后，页面显示定义、基础解释、示例和学习建议。用户还可调用DeepSeek，根据现有术语资料生成"
    "深入含义、实战应用、常见误区和学习建议。"
)
screenshot("图4.7  围棋术语百科页面", "展示术语分类、选中术语详情及AI深入解释区域")
h2("4.8  AI棋手实力对比")
p(
    "用户为棋手A和棋手B分别上传至少一份SGF。系统统计棋局数、平均手数、已决棋局胜率，并从不同"
    "阶段提取角部、中央、边线和停着比例。未运行KataGo时，评分属于基于棋谱特征的启发式估算；"
    "配置KataGo后，用户必须主动点击按钮运行逐手分析，结果才会替换启发式数据。"
)
p(
    "页面展示棋手画像、阶段评分、能力雷达图、分组柱状图、优势趋势、对战预测和代表棋局。真实"
    "KataGo模式还显示胜率曲线、逐手推荐与损失表。训练建议和完整报告由DeepSeek按按钮触发生成，"
    "并通过文件摘要与分析模式标识缓存，避免棋谱变化后沿用旧报告。"
)
screenshot("图4.8  AI棋手对比基础结果", "两组真实SGF的统计指标、画像、阶段评分和雷达图")
screenshot("图4.9  对战预测与代表棋局", "展示双方预测胜率、解释及代表棋局卡片")
screenshot("图4.10  KataGo逐手分析结果（可选）", "仅在本机已真实配置KataGo并运行成功后截图；否则保留占位")
h2("4.9  异常处理与降级")
p(
    "DeepSeek服务分别处理Key缺失、鉴权失败、限流、网络连接和API状态错误，并转换为用户可理解的"
    "中文信息。知识库初始化发生异常时，聊天服务使用EmptyKnowledgeBase继续提供无RAG问答。"
    "KataGo未配置时页面显示基础评分模式，分析超时、进程退出或协议错误时抛出KataGoError。该设计"
    "保证可选组件故障不会被描述为成功，也不会阻断不依赖它的页面。"
)

h1("5  核心算法与数据处理")
h2("5.1  文档切分")
p(
    "知识库首先压缩连续空白，然后按固定窗口切分。若窗口末端附近存在中文句号、逗号、分号、"
    "换行或空格，则优先在该边界结束；下一片段从“上一片段结束位置减去重叠量”开始。重叠可以"
    "减少语义被窗口边界截断的问题，但也会增加索引项数量。空文档不会生成片段。"
)
h2("5.2  本地哈希向量")
p(
    "向量化输入包括去空白后的相邻中文字符二元组和英文、数字词元。每个词元使用BLAKE2b生成"
    "8字节摘要，摘要对应的整数决定1024维向量中的位置和正负方向，同一位置可累加。最后进行L2"
    "归一化。设原始向量为v，其归一化结果为v'=v/||v||₂。FAISS对归一化向量计算内积时，其结果"
    "可视为余弦相似度。该方法速度快、无需模型文件，但对同义词和上下文语义的识别较弱。"
)
h2("5.3  SGF启发式特征")
p(
    "系统根据总手数划分阶段：布局结束位置取50与“总手数25%且至少12手”中的较小值，官子从总手数"
    "约72%处开始。布局统计角部落子比例，中盘统计中央区域比例，官子统计边线区域比例，并计算"
    "停一手比例。这些指标只能近似反映落点分布，不能直接证明某手棋质量。"
)
h2("5.4  棋力评分")
p(
    "在无引擎模式下，基础分由棋谱胜率与落点分布共同构成，再将各阶段分限制在0至100。综合分公式为："
    "R=0.30×Ropening+0.45×Rmiddlegame+0.25×Rendgame。由于输入是统计特征，界面明确标注“SGF启发式"
    "估算”，报告不得把该分数解释为正式段位。"
)
p(
    "KataGo模式依据逐手胜率损失、目数损失、恶手数和准确率计算阶段分。布局取第1至50手，中盘取"
    "第51至150手，官子取第151手以后。系统把胜率损失较大或目数损失较大的着手计为失误，并统计"
    "开局、中盘和官子的不同准确率阈值。"
)
h2("5.5  对战预测")
p(
    "双方预测使用综合评分差的Logistic函数：PA=1/[1+exp(-(RA-RB)/10)]，PB=1-PA。算法同时找出"
    "布局、中盘和官子三个阶段中绝对分差最大的阶段，生成文字解释。该预测只描述所上传棋谱在"
    "当前模型下的相对结果，不代表正式赛事概率。"
)
h2("5.6  代表棋局选择")
p(
    "系统分别对每一局计算手数与单局评分，并以“相对平均手数距离+相对总体评分距离”为选择代价，"
    "取代价最小的棋局作为代表棋局。该策略寻找最接近棋手整体统计水平的棋局，而不是选择最高分"
    "棋局或最精彩棋局。"
)

h1("6  系统测试与案例分析")
h2("6.1  测试环境与方法")
p(
    "本报告生成前对app.py、pages、src和utils执行Python compileall静态编译检查，结果通过。由于"
    "DeepSeek需要有效网络与个人API Key，KataGo需要用户另行准备可执行文件、神经网络模型和分析"
    "配置，本次检查未把在线模型返回质量或KataGo数值写成已经验证的实验结果。完整验收应在实际"
    "部署环境中补充功能截图、响应时间和真实棋谱结果。"
)
h2("6.2  功能测试用例")
table(
    ["编号", "测试内容", "预期结果", "代码状态"],
    [
        ["T1", "启动与页面导入", "全部Python模块可编译", "已通过静态编译"],
        ["T2", "缺少DeepSeek Key", "显示配置错误，不产生虚假回答", "已实现异常路径"],
        ["T3", "知识库重建", "生成FAISS与JSON元数据", "已实现，需运行验证"],
        ["T4", "损坏SGF上传", "显示无法解析提示并停止", "已实现异常路径"],
        ["T5", "非十九路SGF", "提示当前仅支持十九路", "已实现限制检查"],
        ["T6", "棋盘重复落点", "已有交叉点不允许再次落子", "已实现"],
        ["T7", "未配置KataGo", "显示启发式基础评分模式", "已实现降级"],
        ["T8", "两组多SGF对比", "生成统计、评分、图表和预测", "已实现，需样本验证"],
    ],
    [1.2, 3.5, 6.5, 3.7],
)
caption("表6.1  核心功能测试用例")
h2("6.3  典型案例一：知识增强问答")
p(
    "测试时可在知识库中加入围棋规则资料，重建索引后询问“打劫是什么意思”。应检查回答是否优先"
    "使用资料中的定义、是否保持多轮上下文，以及资料无相关内容时是否避免声称引用了不存在的"
    "片段。由于当前界面未单独显示检索命中详情，建议测试记录同时保存知识文档、问题和回答截图。"
)
screenshot("图6.1  RAG问答案例", "使用真实API和已构建知识库完成一次围棋知识问答")
h2("6.4  典型案例二：棋谱复盘")
p(
    "上传有效十九路SGF后，从第0手播放到中盘局面，检查棋手信息、手数、提子结果和最近十手。再"
    "调用AI分析，确认输出包含局势评价、关键问题手、推荐下一步和教学解释。由于这里使用的是语言"
    "模型坐标描述，不能以该输出代替KataGo最佳手。"
)
screenshot("图6.2  棋谱逐手复盘案例", "同一SGF在某个中盘手数下的棋盘、最近十手和AI意见")
h2("6.5  典型案例三：棋手对比")
p(
    "分别上传两名棋手的多份SGF，检查系统推断的棋手名是否正确、决定局数量是否与RE属性一致、"
    "双方预测胜率之和是否为100%。基础模式的报告中必须注明启发式来源。若补充KataGo测试，应记录"
    "模型文件、配置、visits、运行时间，并验证界面显示engine_based数据后再截图。"
)
screenshot("图6.3  两名棋手综合对比案例", "使用真实SGF展示双方综合评分、雷达图、趋势和预测")
h2("6.6  存在问题")
numbered("交互棋盘未实现劫、自杀、终局数目等完整规则，也未提供悔棋、停一手与SGF导出。")
numbered("四种训练模式尚未形成不同业务逻辑，AI陪练不会自动选择并落下一手棋。")
numbered("SGF复盘只处理主变化和普通落子，未完整呈现摆设子、让子、分支、注释与全部属性。")
numbered("哈希向量检索轻量但语义能力有限，知识库没有重排、命中片段展示和检索评测。")
numbered("知识库管理没有单文件删除、重命名、预览、OCR和增量更新。")
numbered("项目没有用户登录、数据库持久化、自动化测试、持续集成、生产监控和权限隔离。")
numbered("AI返回内容存在不确定性；局面分析中的自然语言推荐不能冒充围棋引擎精确结果。")

h1("总结与展望")
p(
    "本实践完成了一套基于Streamlit、DeepSeek、本地RAG、SGF和可选KataGo的围棋AI智能助手原型。"
    "系统已真实实现围棋知识展示、多轮AI问答、TXT/PDF知识库管理、十九路棋盘交互、SGF主变化"
    "复盘、术语百科和双棋手多棋谱比较。服务层对AI异常进行统一处理，知识库和KataGo均设计了"
    "明确的可用性检测与降级路径，从而避免将不可用组件描述为成功能力。"
)
p(
    "项目的主要工程价值体现在领域功能组合和模块边界设计：本地资料通过FAISS增强问答；自定义"
    "组件实现棋盘交互；sgfmill与数据类完成棋谱结构化；启发式评分保证没有KataGo时仍可展示基础"
    "统计；真实引擎接入后又能扩展到逐手损失指标。与此同时，现有原型还不能替代完整围棋规则"
    "引擎或专业教练。"
)
p(
    "后续工作可以分为四个方向：第一，引入成熟围棋规则库，补全劫、禁入点、终局与SGF导出，并"
    "实现真正的AI陪练；第二，使用中文语义Embedding与重排模型提升RAG质量，增加检索证据展示；"
    "第三，完善SGF分支、注释、摆设子和KataGo复盘集成；第四，补充用户体系、学习进度、自动化"
    "测试、容器部署、日志监控与性能评估，使系统从课程实践原型逐步演进为可持续维护的应用。"
)

h1("参考文献")
references = [
    "[1] Streamlit. Streamlit Documentation[EB/OL]. https://docs.streamlit.io/.",
    "[2] Johnson J, Douze M, Jégou H. Billion-scale similarity search with GPUs[J]. IEEE Transactions on Big Data, 2019, 7(3): 535-547.",
    "[3] Wu D J. Accelerating Self-Play Learning in Go[J/OL]. arXiv:1902.10565, 2019.",
    "[4] Smart Game Format. SGF FF[4] Specification[EB/OL]. https://www.red-bean.com/sgf/.",
    "[5] OpenAI. OpenAI Python Library[EB/OL]. https://github.com/openai/openai-python.",
    "[6] DeepSeek. DeepSeek API Documentation[EB/OL]. https://api-docs.deepseek.com/.",
    "[7] Meta AI. FAISS: A Library for Efficient Similarity Search[EB/OL]. https://github.com/facebookresearch/faiss.",
    "[8] GoChatbot项目源代码：app.py、pages、src与utils目录，2026.",
]
for ref in references:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.hanging_indent = Cm(0.74)
    font(paragraph.add_run(ref), size=10.5)

h1("附录A  运行与配置说明")
p("项目建议使用Python 3.10或更高版本。基本运行步骤如下：")
for line in (
    "python -m venv .venv",
    ".\\.venv\\Scripts\\Activate.ps1",
    "pip install -r requirements.txt",
    "streamlit run app.py",
):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(1.0)
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_after = Pt(3)
    font(paragraph.add_run(line), "Consolas", 10.5)
p(
    "DeepSeek功能需要在.env中配置DEEPSEEK_API_KEY，可选设置DEEPSEEK_BASE_URL和DEEPSEEK_MODEL。"
    "知识库目录可通过KNOWLEDGE_BASE_PATH与VECTOR_STORE_PATH覆盖。KataGo逐手分析必须同时配置"
    "KATAGO_EXECUTABLE、KATAGO_MODEL和KATAGO_CONFIG；KATAGO_MAX_VISITS越高通常越稳定，但耗时"
    "也会增加。真实密钥不应写入报告、截图或版本库。"
)
h1("附录B  截图替换清单")
table(
    ["图号", "应替换的真实材料"],
    [
        ["图3.1", "系统分层架构图"],
        ["图3.2", "AI问答与RAG流程图"],
        ["图3.3", "棋手对比业务流程图"],
        ["图4.1", "项目目录结构"],
        ["图4.2", "系统首页"],
        ["图4.3", "AI导师对话"],
        ["图4.4", "知识库管理"],
        ["图4.5", "交互棋盘与AI分析"],
        ["图4.6", "SGF棋谱复盘"],
        ["图4.7", "术语百科"],
        ["图4.8—4.9", "棋手对比、预测与代表棋局"],
        ["图4.10", "仅在真实KataGo运行成功后替换"],
        ["图6.1—6.3", "三个实际测试案例"],
    ],
    [3.0, 11.9],
)

# Add keep-with-next and orphan control to body paragraphs.
for paragraph in doc.paragraphs:
    p_pr = paragraph._p.get_or_add_pPr()
    if paragraph.style.name.startswith("Heading"):
        keep_next = OxmlElement("w:keepNext")
        p_pr.append(keep_next)
    widow = OxmlElement("w:widowControl")
    p_pr.append(widow)

doc.core_properties.title = "围棋AI智能助手系统设计与实现"
doc.core_properties.subject = "本科生专业实践报告"
doc.core_properties.keywords = "围棋, DeepSeek, RAG, FAISS, SGF, KataGo"
doc.core_properties.comments = "基于GoChatbot当前代码生成，截图位置保留为占位框。"
doc.save(OUT)
print(OUT.resolve())
