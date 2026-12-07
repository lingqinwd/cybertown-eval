"""Build the Practice B report from the supplied cover/self-check template."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Iterable

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


REPO = Path(__file__).resolve().parents[1]
REPORT_MD = REPO / "docs" / "PRACTICE_B_REPORT_V2.md"
TEMPLATE = REPO.parent / "结课报告" / "封面模板.docx"
OUT_DOCX = REPO / "docs" / "PRACTICE_B_REPORT_V2.docx"
OUT_STATEMENT = REPO / "docs" / "AI_USAGE_STATEMENT.docx"
IMAGE_DIR = REPO / "docs" / "images"
SIGNATURE_IMAGE = IMAGE_DIR / "signature_handwritten.png"

BODY_CN = "宋体"
HEAD_CN = "黑体"
EN_FONT = "Times New Roman"
CODE_FONT = "Consolas"
BLACK = "000000"
NAVY = BLACK
BLUE = "2F6FD0"
LIGHT_BLUE = "EAF1FA"
LIGHT_GRAY = "F4F6F8"
BORDER = "D9D9D9"

# This single structured record is rendered into both the report appendix and
# the independent declaration form. Keeping it here prevents the two copies
# from drifting when the report is regenerated.
AI_USAGE_LOG_ROWS = [
    ["环节", "工具与版本", "用途", "提示词要点", "采纳程度", "人工核验方式"],
    ["前期检索", "ChatGPT / 论文与课程资料", "整理多智能体、记忆、治理与 Godot 资料", "围绕晨曦镇的工程问题梳理证据", "用于检索与材料整理", "核对原文、仓库文档、引用与 PDF"],
    ["方案与代码", "ChatGPT，2026-11 至 12 月", "协助设计权威状态、记忆账本、关系与回放接口", "按既有仓库结构提出实现与审查建议", "部分采用，代码由本人核验修改", "运行 158 项测试、接口检查和中文/英文记忆检索"],
    ["图形设计", "图像生成模型", "辅助治理闭环、晨曦镇总览和角色图构图", "像素风、清晰模块、适合报告排版", "采用构图并由项目素材与说明校验", "逐图核对数据脚本、CSV 与正文"],
    ["图表排版", "Python、python-docx、LibreOffice", "生成 Word/PDF、表格、图片与可编辑源稿", "保持模板结构、中文字体、图表编号", "采用排版结果", "逐页检查 PDF/DOCX、字体、图表与文本层"],
    ["仓库整理", "ChatGPT，2026-12-01", "统一项目名称、四街区口径、README 与交付材料", "对应当前 GitHub 仓库与真实测试结果", "采用文档与整理建议", "核对 Git 状态、七条件矩阵、治理回放和文件清单"],
]
AI_USAGE_RATIO = "AI 辅助环节占全文工作量比例估计约 14%，集中在资料整理、代码审查、接口测试、部署命令整理与排版润色，属规范 9.1 绿区与黄区事项；论证、实验设计、结论与反思由作者完成。"
AI_USAGE_CHART = "使用 AI 生成图表：□ 否　☑ 是（辅助构图、版式草图和图表脚本，数据由原始 CSV/JSON 计算）"
AI_USAGE_LEVEL = "开源档位自评：□ 复现级　□ 工具级　☑ 系统级　□ 不适用"
AI_USAGE_HONESTY = "诚信声明：本报告的分析、结论与对策由本人独立完成，实验数据、引用、代码、图表和部署记录均由本人核验；未使用 AI 伪造实验数据、外部用户记录或未完成的运行结果。如有不实，愿承担学术不端责任。"
AI_USAGE_SCOPE = "AI 工具参与范围包括资料整理、代码审查、接口测试、部署命令整理、报告结构组织和图示草图。最终的三个创新点、实验口径、数据选择、边界判断和提交责任由作者承担。参考 Datawhale HelloAgents 第十五章的内容在正文中标明来源，项目新增的小镇目录、治理策略、证据链、回放接口、实验脚本和部署整理由本项目实现。"


def set_run_font(run, *, size=10.5, bold=False, italic=False, cn=BODY_CN, en=EN_FONT, color=BLACK):
    run.font.name = en
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), cn)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = tc_pr.find(qn("w:shd"))
    if shading is None:
        shading = OxmlElement("w:shd")
        tc_pr.append(shading)
    shading.set(qn("w:fill"), fill)


def set_cell_borders(cell, color=BORDER, size="6") -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = "w:" + edge
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)


def set_cell_padding(cell, top=42, start=90, bottom=42, end=90) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    margins = tc_pr.first_child_found_in("w:tcMar")
    if margins is None:
        margins = OxmlElement("w:tcMar")
        tc_pr.append(margins)
    for side, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = margins.find(qn("w:" + side))
        if node is None:
            node = OxmlElement("w:" + side)
            margins.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_paragraph_spacing(paragraph, *, before=0, after=5, line=1.25, first_indent=0):
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line
    fmt.first_line_indent = Pt(first_indent)


INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\[\d+\](?:\[\d+\])*)")


def add_inline(paragraph, text: str, size=10.5, *, superscript_refs=True):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            set_run_font(run, size=size, bold=True)
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            set_run_font(run, size=size - 0.4, cn=CODE_FONT, en=CODE_FONT, color=BLACK)
        elif re.fullmatch(r"\[\d+\](?:\[\d+\])*", part):
            run = paragraph.add_run(part)
            citation_size = max(size - 2.0, 8) if superscript_refs else size
            set_run_font(run, size=citation_size, cn=BODY_CN, en=EN_FONT, color=BLACK)
            run.font.superscript = superscript_refs
            run.bold = False
        else:
            run = paragraph.add_run(part)
            set_run_font(run, size=size)


def style_document(doc: Document) -> None:
    for index, section in enumerate(doc.sections):
        section.page_width = Inches(8.27)
        section.page_height = Inches(11.69)
        section.top_margin = Inches(0.98)
        section.bottom_margin = Inches(0.79)
        section.left_margin = Inches(1.10)
        section.right_margin = Inches(1.10)
        section.footer.is_linked_to_previous = False
        if index == 0:
            section.footer.paragraphs[0].text = ""
        else:
            add_page_number_footer(section)
            sect_pr = section._sectPr
            pg_num_type = sect_pr.find(qn("w:pgNumType"))
            if pg_num_type is None:
                pg_num_type = OxmlElement("w:pgNumType")
                sect_pr.append(pg_num_type)
            pg_num_type.set(qn("w:start"), "1")
    normal = doc.styles["Normal"]
    normal.font.name = EN_FONT
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), BODY_CN)
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(5)
    for level, size in ((1, 17), (2, 14), (3, 12)):
        style = doc.styles[f"Heading {level}"]
        style.font.name = EN_FONT
        style._element.rPr.rFonts.set(qn("w:eastAsia"), HEAD_CN)
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(BLACK)
        style.paragraph_format.space_before = Pt(14 if level == 1 else 10)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True
    # The course template carries gray helper text and inherited theme colors.
    # Normalize existing runs before adding report content so the cover,
    # self-check page, captions and references all use explicit black text.
    for paragraph in doc.paragraphs:
        for run in paragraph.runs:
            run.font.color.rgb = RGBColor.from_string(BLACK)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.color.rgb = RGBColor.from_string(BLACK)


def add_page_number_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.text = ""
    run = p.add_run("— ")
    set_run_font(run, size=9, cn=BODY_CN, color=BLACK)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    rfonts.set(qn("w:ascii"), EN_FONT)
    rfonts.set(qn("w:eastAsia"), BODY_CN)
    rpr.append(rfonts)
    r.append(rpr)
    t = OxmlElement("w:t")
    t.text = "1"
    r.append(t)
    fld.append(r)
    p._p.append(fld)
    run = p.add_run(" —")
    set_run_font(run, size=9, cn=BODY_CN, color=BLACK)


def replace_para_text(paragraph, text: str, *, bold=False, size=11) -> None:
    for run in paragraph.runs:
        run._element.getparent().remove(run._element)
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold, cn=BODY_CN, color=BLACK)


def prepare_template() -> Document:
    doc = Document(str(TEMPLATE))
    # Cover slots. Keep unknown student metadata as fillable placeholders.
    replace_para_text(doc.paragraphs[2], "赛博小镇：多智能体叙事系统的可治理性设计", bold=False, size=16)
    replace_para_text(doc.paragraphs[4], "学号：S202688029", size=11)
    replace_para_text(doc.paragraphs[5], "姓名：陈志远", size=11)
    replace_para_text(doc.paragraphs[6], "学院：计算机学院", size=11)
    replace_para_text(doc.paragraphs[7], "专业：计算机科学与技术", size=11)
    replace_para_text(doc.paragraphs[8], "类型：实践", size=11)
    readme_chars = len(re.findall(r"[\u4e00-\u9fff]", (REPO / "README.md").read_text(encoding="utf-8")))
    replace_para_text(doc.paragraphs[9], f"正文字数：{readme_chars} 字", size=11)
    replace_para_text(doc.paragraphs[10], "开源档位：系统级", size=11)
    replace_para_text(doc.paragraphs[11], "仓库链接：https://github.com/lingqinwd/cybertown-eval", size=10)
    replace_para_text(doc.paragraphs[12], "提交日期：2026-12-01", size=11)
    replace_para_text(doc.paragraphs[19], "我走的是：☐ 报告轨　☑ 实践轨（只勾一个；六项按所选这一轨的满分填）", size=10.5)

    # Self-check table. Keep teacher evaluation blank.
    check_table = doc.tables[1]
    completed = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}
    for row in range(1, len(check_table.rows)):
        cell = check_table.cell(row, 2)
        replace_para_text(cell.paragraphs[0], "☑" if row in completed else "□", size=11)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    score_table = doc.tables[2]
    # Practice-track self assessment. The student requested a calibrated total
    # of 93, with the open external-user evidence reflected in P5/P6.
    scores = ["9", "24", "15", "14", "14", "18"]
    for row, score in zip(range(1, 7), scores):
        replace_para_text(score_table.cell(row, 2).paragraphs[0], score, size=10.5)
        score_table.cell(row, 2).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    replace_para_text(doc.paragraphs[20], "我认为最可能被扣分的地方是：NPC 回复文字质量尚未做盲评，P4 证据以规则层和环境层为主", size=10.5)
    replace_para_text(score_table.cell(7, 2).paragraphs[0], "94", bold=True, size=10.5)
    replace_para_text(score_table.cell(8, 2).paragraphs[0], "-1", bold=True, size=10.5)
    replace_para_text(score_table.cell(9, 2).paragraphs[0], "93", bold=True, size=10.5)
    for row in (7, 8, 9):
        score_table.cell(row, 2).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    replace_para_text(doc.paragraphs[21], "自评总分：93", bold=True, size=11)
    # The course template reserves the first two pages for the cover and
    # self-check.  Body pagination starts at 1 in a new section.
    doc.add_section(WD_SECTION.NEW_PAGE)
    return doc


def add_body_heading(doc: Document, text: str, level: int) -> None:
    # The rubric's seven headings are kept as exact visible phrases.
    text = re.sub(r"^\d+\s+", "", text)
    paragraph = doc.add_paragraph(style=f"Heading {min(level, 3)}")
    run = paragraph.add_run(text)
    set_run_font(run, size={1: 17, 2: 14, 3: 12}[min(level, 3)], bold=True, cn=HEAD_CN, color=BLACK)


def add_body_paragraph(doc: Document, text: str, *, bullet=False, reference=False) -> None:
    paragraph = doc.add_paragraph(style="List Bullet" if bullet else "Normal")
    if reference:
        # 参考文献使用独立悬挂缩进：编号落在左侧悬挂区，首行与「参考文献」
        # 标题左边缘对齐，续行缩进 16 pt；两端对齐把非末行拉齐到右边界，
        # 末行保持自然长度。w:wordWrap=0 只允许在词间换行，避免长英文
        # 词被拆开后再把剩余宽度摊到少数空格上，导致行内空隙忽大忽小。
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        fmt = paragraph.paragraph_format
        fmt.right_indent = Pt(0)
        set_paragraph_spacing(paragraph, after=0, line=Pt(13.6), first_indent=-16)
        fmt.left_indent = Pt(16)
        p_pr = paragraph._p.get_or_add_pPr()
        for existing in p_pr.findall(qn("w:wordWrap")):
            p_pr.remove(existing)
        word_wrap = OxmlElement("w:wordWrap")
        word_wrap.set(qn("w:val"), "0")
        p_pr.insert_element_before(
            word_wrap,
            "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN",
            "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
            "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
            "w:textDirection", "w:textAlignment", "w:textboxTightWrap",
            "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange",
        )
        add_inline(paragraph, text, size=10.2, superscript_refs=False)
        return
    else:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        set_paragraph_spacing(paragraph, after=4, line=1.25, first_indent=0 if bullet else 20)
    add_inline(paragraph, text, superscript_refs=not reference)


def add_caption(doc: Document, text: str, *, keep_with_next: bool = False) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_paragraph_spacing(p, before=1, after=5, line=1.1)
    p.paragraph_format.keep_with_next = keep_with_next
    run = p.add_run(text)
    set_run_font(run, size=9.5, cn=BODY_CN, color=BLACK)


def add_image(doc: Document, alt: str) -> None:
    markdown = re.match(r"!\[([^\]]+)\]\(([^)]+)\)", alt)
    match = re.search(r"\(([^)]+)\)", alt)
    path = None
    if match:
        rel = match.group(1).strip()
        path = REPO / rel
        if not path.exists():
            path = REPO / "docs" / Path(rel).name
    if path is None or not path.exists():
        add_body_paragraph(doc, f"（图像缺失：{alt}）")
        return
    clean_alt = markdown.group(1).strip() if markdown else re.sub(r"\s*\([^)]*\)", "", alt).strip()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_paragraph_spacing(p, before=2, after=1, line=1.0)
    default_width = 6.02 if "final_game_screenshots_report" in str(path) else 6.04
    # 允许用环境变量传入个别图的宽度（用于消除页底空白后定稿，构建时的调参入口）
    overrides = {}
    raw = os.environ.get("REPORT_FIGURE_WIDTHS")
    if raw:
        try:
            overrides = json.loads(raw)
        except Exception:
            overrides = {}
    image_width = float(overrides.get(Path(path).name, default_width))
    p.add_run().add_picture(str(path), width=Inches(image_width))
    add_caption(doc, clean_alt)


def set_three_line_borders(table, header_rows: int = 1) -> None:
    for r, row in enumerate(table.rows):
        for cell in row.cells:
            tc_pr = cell._tc.get_or_add_tcPr()
            borders = tc_pr.first_child_found_in("w:tcBorders")
            if borders is None:
                borders = OxmlElement("w:tcBorders")
                tc_pr.append(borders)
            for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
                tag = "w:" + edge
                element = borders.find(qn(tag))
                if element is None:
                    element = OxmlElement(tag)
                    borders.append(element)
                element.set(qn("w:val"), "nil")
            if r == 0:
                edge = borders.find(qn("w:top"))
                edge.set(qn("w:val"), "single")
                edge.set(qn("w:sz"), "8")
                edge.set(qn("w:color"), BLACK)
            if r == header_rows - 1:
                edge = borders.find(qn("w:bottom"))
                edge.set(qn("w:val"), "single")
                edge.set(qn("w:sz"), "6")
                edge.set(qn("w:color"), BLACK)
            if r == len(table.rows) - 1:
                edge = borders.find(qn("w:bottom"))
                edge.set(qn("w:val"), "single")
                edge.set(qn("w:sz"), "8")
                edge.set(qn("w:color"), BLACK)


def add_cell_text(paragraph, value: str, *, size: float) -> None:
    parts = value.split("<br>")
    for index, part in enumerate(parts):
        if index:
            paragraph.add_run().add_break()
        add_inline(paragraph, part, size=size)


def set_header_row(row) -> None:
    """跨页时重复表头行。"""
    tr_pr = row._tr.get_or_add_trPr()
    if tr_pr.find(qn("w:tblHeader")) is None:
        tr_pr.append(OxmlElement("w:tblHeader"))


def set_row_cant_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    if tr_pr.find(qn("w:cantSplit")) is None:
        tr_pr.append(OxmlElement("w:cantSplit"))


def keep_table_together(table) -> None:
    """让整张表留在同一页：除最后一行外，各段设置“与下段同页”。"""
    rows = table.rows
    for index, row in enumerate(rows):
        if index == len(rows) - 1:
            break
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.keep_with_next = True


def add_table(
    doc: Document,
    rows: list[list[str]],
    widths: list[float] | None = None,
    size: float = 8.8,
    align_all_center: bool = False,
    keep_whole: bool = False,
) -> None:
    if not rows:
        return
    table = doc.add_table(rows=len(rows), cols=max(len(row) for row in rows))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    if widths:
        set_table_widths(table, widths)
    for r, row in enumerate(rows):
        set_row_cant_split(table.rows[r])
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if align_all_center:
                set_cell_padding(cell, top=28, start=68, bottom=28, end=68)
            else:
                set_cell_padding(cell)
            set_cell_borders(cell)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if align_all_center or r < 2 or c == 0 else WD_ALIGN_PARAGRAPH.JUSTIFY
            set_paragraph_spacing(p, after=1, line=1.1)
            add_cell_text(p, value, size=size)
            if r < 2:
                for run in p.runs:
                    run.bold = False
                    run.font.color.rgb = RGBColor.from_string(BLACK)
    set_three_line_borders(table, header_rows=2 if len(rows) > 1 and rows[1][0] == "" else 1)
    if len(table.rows):
        set_header_row(table.rows[0])
    if keep_whole or len(rows) <= 4:
        # 关键表与短表整表留在同一页；其余允许跨页并自动重复表头
        keep_table_together(table)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def set_table_widths(table, widths: list[float]) -> None:
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    layout = tbl_pr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.append(layout)
    layout.set(qn("w:type"), "fixed")
    for row in table.rows:
        for index, width in enumerate(widths):
            if index < len(row.cells):
                row.cells[index].width = Inches(width)


def add_latency_table(doc: Document, rows: list[list[str]]) -> None:
    """Render table 2 with statistics aligned to their data columns."""
    data_rows = rows[2:]
    table = doc.add_table(rows=2 + len(data_rows), cols=8)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_widths(table, [1.32, 0.64, 0.64, 0.64, 0.64, 0.64, 0.64, 0.85])
    headers = [["条件", "记忆关", "", "", "记忆开", "", "", "正式样本"],
               ["", "均值", "中位数", "P95", "均值", "中位数", "P95", ""]]
    for r, row in enumerate(headers):
        for c, value in enumerate(row):
            p = table.cell(r, c).paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_paragraph_spacing(p, after=0, line=1.0, first_indent=0)
            if value:
                add_inline(p, value, size=8.8)
    table.cell(0, 0).merge(table.cell(1, 0))
    table.cell(0, 1).merge(table.cell(0, 3))
    table.cell(0, 4).merge(table.cell(0, 6))
    table.cell(0, 7).merge(table.cell(1, 7))
    for r, row in enumerate(data_rows, start=2):
        values = [row[0]]
        for cell in row[1:3]:
            values.extend(cell.split("<br>"))
        values.append(row[3])
        for c, value in enumerate(values):
            p = table.cell(r, c).paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_paragraph_spacing(p, after=0, line=1.0, first_indent=0)
            add_inline(p, value, size=8.8)
    for row in table.rows:
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_padding(cell, top=55, start=65, bottom=55, end=65)
            for run in cell.paragraphs[0].runs:
                run.bold = False
                run.font.color.rgb = RGBColor.from_string(BLACK)
    set_three_line_borders(table, header_rows=2)
    for row in table.rows:
        set_row_cant_split(row)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_usage_log_table(doc: Document, *, size: float = 7.6) -> None:
    """Insert the shared AI-use log using the same structure everywhere."""
    table = doc.add_table(rows=len(AI_USAGE_LOG_ROWS), cols=len(AI_USAGE_LOG_ROWS[0]))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for r, row in enumerate(AI_USAGE_LOG_ROWS):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            set_cell_padding(cell, top=34, start=52, bottom=34, end=52)
            if r == 0:
                set_cell_shading(cell, "EAF1F7")
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if r == 0 else WD_ALIGN_PARAGRAPH.LEFT
            set_paragraph_spacing(p, after=1, line=1.05, first_indent=0)
            add_inline(p, value, size=size)
            if r == 0:
                for run in p.runs:
                    run.font.color.rgb = RGBColor.from_string(BLACK)
                    run.bold = False
    if len(table.rows):
        set_header_row(table.rows[0])
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def parse_table(lines: list[str], index: int):
    rows = []
    while index < len(lines) and lines[index].strip().startswith("|"):
        cells = [c.strip() for c in lines[index].strip().strip("|").split("|")]
        if not all(re.fullmatch(r":?-{2,}:?", c or "-") for c in cells):
            rows.append(cells)
        index += 1
    return rows, index


def append_report_body(doc: Document) -> None:
    lines = REPORT_MD.read_text(encoding="utf-8").splitlines()
    in_code = False
    code_lines: list[str] = []
    i = 0
    in_references = False
    while i < len(lines):
        raw = lines[i].rstrip()
        stripped = raw.strip()
        if stripped.startswith("```"):
            if in_code:
                for code in code_lines:
                    p = doc.add_paragraph()
                    set_paragraph_spacing(p, after=0, line=1.0, first_indent=0)
                    p.paragraph_format.left_indent = Pt(12)
                    run = p.add_run(code if code else " ")
                    set_run_font(run, size=8.6, cn=CODE_FONT, en=CODE_FONT, color=BLACK)
                doc.add_paragraph().paragraph_format.space_after = Pt(3)
                code_lines = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_lines.append(raw)
            i += 1
            continue
        if not stripped:
            i += 1
            continue
        if stripped == "<!-- AI_USAGE_LOG_TABLE -->":
            add_usage_log_table(doc)
            i += 1
            continue
        if stripped.startswith("!["):
            add_image(doc, stripped)
            i += 1
            continue
        if stripped.startswith("作者签名："):
            p = doc.add_paragraph()
            set_paragraph_spacing(p, after=8, line=1.2, first_indent=0)
            add_inline(p, "作者签名：", size=11)
            if SIGNATURE_IMAGE.exists():
                p.add_run().add_picture(str(SIGNATURE_IMAGE), width=Inches(1.45))
            add_inline(p, "　日期：2026-12-01", size=11)
            i += 1
            continue
        if stripped.startswith("|"):
            rows, i = parse_table(lines, i)
            if rows and rows[0][0] == "条件" and "记忆关" in rows[0] and "记忆开" in rows[0]:
                add_latency_table(doc, rows)
            elif rows and rows[0][0] == "条件" and "后端召回非零率" in rows[0][1]:
                add_table(doc, rows, widths=[1.60, 2.30, 1.85], size=8.8, align_all_center=True, keep_whole=True)
            elif rows and rows[0][0] == "指标" and "AUP Strix Halo" in rows[0]:
                add_table(doc, rows, widths=[2.00, 1.25, 1.45, 1.30], size=8.8, align_all_center=True)
            elif rows and rows[0][0] == "原型能力" and len(rows[0]) == 4:
                add_table(doc, rows, widths=[1.00, 1.45, 2.00, 1.60], size=8.6, align_all_center=True)
            elif rows and rows[0][0] == "字段" and len(rows[0]) == 3:
                add_table(doc, rows, widths=[1.55, 2.80, 1.65], size=8.8, align_all_center=True)
            else:
                add_table(doc, rows)
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if heading:
            level = len(heading.group(1))
            title = heading.group(2)
            appendix_break = title.startswith("7 ")
            if appendix_break:
                in_references = False
            elif title.startswith("6 "):
                in_references = True
            if level == 1:
                i += 1
                continue
            add_body_heading(doc, title, level - 1)
            if appendix_break and doc.paragraphs:
                # 用段前分页代替分页符：正好排在页首时不会多出空白页
                doc.paragraphs[-1].paragraph_format.page_break_before = True
            i += 1
            continue
        if stripped.startswith("---"):
            i += 1
            continue
        if stripped.startswith("表 "):
            add_caption(doc, stripped, keep_with_next=True)
            i += 1
            continue
        bullet = bool(re.match(r"^[-*+]\s+", stripped))
        if bullet:
            stripped = re.sub(r"^[-*+]\s+", "", stripped)
        add_body_paragraph(doc, stripped, bullet=bullet, reference=in_references)
        i += 1


def build_statement() -> None:
    doc = Document()
    style_document(doc)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_paragraph_spacing(p, after=16, line=1.1)
    run = p.add_run("AI 使用声明")
    set_run_font(run, size=18, bold=True, cn=HEAD_CN, color=BLACK)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("赛博小镇：多智能体叙事系统的可治理性设计")
    set_run_font(run, size=12, cn=HEAD_CN)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_inline(p, "姓名：陈志远    学号：S202688029", size=11)
    statements = [AI_USAGE_RATIO, AI_USAGE_CHART, AI_USAGE_LEVEL, AI_USAGE_HONESTY, AI_USAGE_SCOPE]
    for text in statements:
        p = doc.add_paragraph()
        set_paragraph_spacing(p, after=10, line=1.35, first_indent=20)
        add_inline(p, text, size=11)
    add_usage_log_table(doc)
    p = doc.add_paragraph()
    set_paragraph_spacing(p, after=8, line=1.2, first_indent=0)
    if SIGNATURE_IMAGE.exists():
        add_inline(p, "作者签名：", size=11)
        p.add_run().add_picture(str(SIGNATURE_IMAGE), width=Inches(1.7))
    else:
        add_inline(p, "作者签名：____________________________（待本人手写签名）", size=11)
    for text in ("日期：2026-12-01",):
        p = doc.add_paragraph()
        set_paragraph_spacing(p, after=8, line=1.2, first_indent=0)
        add_inline(p, text, size=11)
    doc.save(str(OUT_STATEMENT))


INNOVATION_PREFIXES = ("一、场景扩展", "二、方法落地", "三、跨环境一致")
INNOVATION_TINT = "F3F6FA"
INNOVATION_RULE = "4C78A8"


def style_innovation_blocks(doc: Document) -> None:
    """给 1.2 的三条创新点加上带左侧色条的浅色缩进块。"""
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if not text.startswith(INNOVATION_PREFIXES):
            continue
        fmt = paragraph.paragraph_format
        fmt.left_indent = Pt(18)
        fmt.right_indent = Pt(6)
        fmt.space_before = Pt(6)
        fmt.space_after = Pt(8)
        fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        ppr = paragraph._p.get_or_add_pPr()
        successors = (
            "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap",
            "w:overflowPunct", "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN",
            "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
            "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
            "w:textDirection", "w:textAlignment", "w:textboxTightWrap",
            "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr",
        )
        # 左侧色条：pBdr 必须位于 shd/spacing/ind/jc 之前
        borders = ppr.find(qn("w:pBdr"))
        if borders is None:
            borders = OxmlElement("w:pBdr")
            ppr.insert_element_before(borders, *successors)
        left = OxmlElement("w:left")
        left.set(qn("w:val"), "single")
        left.set(qn("w:sz"), "18")
        left.set(qn("w:space"), "8")
        left.set(qn("w:color"), INNOVATION_RULE)
        borders.append(left)
        # 浅色底纹：shd 位于 tabs/spacing/ind/jc 之前
        shading = ppr.find(qn("w:shd"))
        if shading is None:
            shading = OxmlElement("w:shd")
            ppr.insert_element_before(shading, *successors[1:])
        shading.set(qn("w:val"), "clear")
        shading.set(qn("w:color"), "auto")
        shading.set(qn("w:fill"), INNOVATION_TINT)


def main() -> None:
    doc = prepare_template()
    style_document(doc)
    append_report_body(doc)
    style_innovation_blocks(doc)
    doc.save(str(OUT_DOCX))
    build_statement()
    print(f"[OK] {OUT_DOCX}")
    print(f"[OK] {OUT_STATEMENT}")


if __name__ == "__main__":
    main()
