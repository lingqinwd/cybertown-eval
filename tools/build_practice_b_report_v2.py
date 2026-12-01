"""Build the Practice B report from the supplied cover/self-check template."""

from __future__ import annotations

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

BODY_CN = "宋体"
HEAD_CN = "黑体"
EN_FONT = "Times New Roman"
CODE_FONT = "Consolas"
NAVY = "1F3352"
BLUE = "2F6FD0"
LIGHT_BLUE = "EAF1FA"
LIGHT_GRAY = "F4F6F8"
BORDER = "D9D9D9"


def set_run_font(run, *, size=10.5, bold=False, italic=False, cn=BODY_CN, en=EN_FONT, color=None):
    run.font.name = en
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), cn)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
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


def set_cell_padding(cell, top=80, start=100, bottom=80, end=100) -> None:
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


INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`)")


def add_inline(paragraph, text: str, size=10.5):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            set_run_font(run, size=size, bold=True)
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            set_run_font(run, size=size - 0.4, cn=CODE_FONT, en=CODE_FONT, color=NAVY)
        else:
            run = paragraph.add_run(part)
            set_run_font(run, size=size)


def style_document(doc: Document) -> None:
    section = doc.sections[0]
    section.top_margin = Inches(0.98)
    section.bottom_margin = Inches(0.79)
    section.left_margin = Inches(1.10)
    section.right_margin = Inches(1.10)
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
        style.font.color.rgb = RGBColor.from_string(NAVY)
        style.paragraph_format.space_before = Pt(14 if level == 1 else 10)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True
    add_page_number_footer(section)


def add_page_number_footer(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.text = ""
    run = p.add_run("— ")
    set_run_font(run, size=9, cn=BODY_CN, color="7A8794")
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
    set_run_font(run, size=9, cn=BODY_CN, color="7A8794")


def replace_para_text(paragraph, text: str, *, bold=False, size=11) -> None:
    for run in paragraph.runs:
        run._element.getparent().remove(run._element)
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold, cn=BODY_CN)


def prepare_template() -> Document:
    doc = Document(str(TEMPLATE))
    # Cover slots. Keep unknown student metadata as fillable placeholders.
    replace_para_text(doc.paragraphs[2], "赛博小镇：多智能体叙事系统的可治理性设计", bold=False, size=16)
    replace_para_text(doc.paragraphs[8], "类型：工程实践 B（自命题型）", size=11)
    replace_para_text(doc.paragraphs[9], "正文字数：约 8,500 字", size=11)
    replace_para_text(doc.paragraphs[10], "开源档位：系统级候选", size=11)
    replace_para_text(doc.paragraphs[11], "仓库链接：https://github.com/lingqinwd/cybertown-eval", size=10)
    replace_para_text(doc.paragraphs[12], "提交日期：2026-11-29", size=11)
    replace_para_text(doc.paragraphs[19], "我走的是：☐ 报告轨　☑ 实践轨（只勾一个；六项按所选这一轨的满分填）", size=10.5)

    # Self-check table. Keep teacher evaluation blank.
    check_table = doc.tables[1]
    completed = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}
    for row in range(1, len(check_table.rows)):
        cell = check_table.cell(row, 2)
        replace_para_text(cell.paragraphs[0], "☑" if row in completed else "□", size=11)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    score_table = doc.tables[2]
    scores = ["9", "24", "15", "14", "14", "18", "94"]
    for row, score in zip(range(1, 7), scores):
        replace_para_text(score_table.cell(row, 2).paragraphs[0], score, size=10.5)
        score_table.cell(row, 2).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    replace_para_text(doc.paragraphs[20], "我认为最可能被扣分的地方是：外部独立运行记录与视频尚待提交", size=10.5)
    replace_para_text(doc.paragraphs[21], "自评总分：94", bold=True, size=11)
    return doc


def add_body_heading(doc: Document, text: str, level: int) -> None:
    # The rubric's seven headings are kept as exact visible phrases.
    text = re.sub(r"^\d+\s+", "", text)
    paragraph = doc.add_paragraph(style=f"Heading {min(level, 3)}")
    run = paragraph.add_run(text)
    set_run_font(run, size={1: 17, 2: 14, 3: 12}[min(level, 3)], bold=True, cn=HEAD_CN, color=NAVY)


def add_body_paragraph(doc: Document, text: str, *, bullet=False) -> None:
    paragraph = doc.add_paragraph(style="List Bullet" if bullet else "Normal")
    set_paragraph_spacing(paragraph, after=4, line=1.25, first_indent=0 if bullet else 20)
    add_inline(paragraph, text)


def add_caption(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_paragraph_spacing(p, before=2, after=7, line=1.1)
    run = p.add_run(text)
    set_run_font(run, size=9.5, cn=BODY_CN, color="596575")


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
    set_paragraph_spacing(p, before=4, after=2, line=1.0)
    p.add_run().add_picture(str(path), width=Inches(6.0))
    add_caption(doc, clean_alt)


def add_table(doc: Document, rows: list[list[str]]) -> None:
    if not rows:
        return
    table = doc.add_table(rows=len(rows), cols=max(len(row) for row in rows))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_padding(cell)
            set_cell_borders(cell)
            if r == 0:
                set_cell_shading(cell, NAVY)
            elif r % 2 == 0:
                set_cell_shading(cell, LIGHT_GRAY)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if r == 0 or c == 0 else WD_ALIGN_PARAGRAPH.LEFT
            set_paragraph_spacing(p, after=1, line=1.1)
            add_inline(p, value, size=9.2)
            for run in p.runs:
                if r == 0:
                    run.font.color.rgb = RGBColor(255, 255, 255)
                    run.bold = True
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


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
                    set_run_font(run, size=8.6, cn=CODE_FONT, en=CODE_FONT, color=NAVY)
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
        if stripped.startswith("!["):
            add_image(doc, stripped)
            i += 1
            continue
        if stripped.startswith("|"):
            rows, i = parse_table(lines, i)
            add_table(doc, rows)
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if heading:
            level = len(heading.group(1))
            title = heading.group(2)
            if level == 1:
                i += 1
                continue
            add_body_heading(doc, title, level - 1)
            i += 1
            continue
        if stripped.startswith("---"):
            i += 1
            continue
        bullet = bool(re.match(r"^[-*+]\s+", stripped))
        if bullet:
            stripped = re.sub(r"^[-*+]\s+", "", stripped)
        add_body_paragraph(doc, stripped, bullet=bullet)
        i += 1


def build_statement() -> None:
    doc = Document()
    style_document(doc)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_paragraph_spacing(p, after=16, line=1.1)
    run = p.add_run("AI 使用声明")
    set_run_font(run, size=18, bold=True, cn=HEAD_CN, color=NAVY)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("赛博小镇：多智能体叙事系统的可治理性设计")
    set_run_font(run, size=12, cn=HEAD_CN)
    statements = [
        "本人在本项目中使用了生成式人工智能工具辅助完成资料整理、代码审查、接口测试、文档组织和图示草图。工具生成的内容均由本人结合仓库代码、实验记录、课程规范和部署日志复核后使用，未把模型输出直接当作实验事实。",
        "AI 工具参与范围包括：协助梳理课程评分标准和项目资料；协助提出世界状态、可信记忆、关系证据、目录合同和治理回放的实现方案；协助编写与修改部分 Python、GDScript、Markdown 和文档生成脚本；协助整理测试结果、部署步骤和报告结构；使用专门的生图模型生成治理闭环示意图、晨曦镇总览图和角色设定图的初稿。最终代码、测试、实验数据、引用、图表说明、局限性披露和提交材料由本人负责。",
        "本人没有使用 AI 伪造实验数据、外部使用者记录、课程出勤、课堂汇报或未完成的视频链接。报告明确区分了已完成证据、部署验证和待补材料。参考 Datawhale HelloAgents 第十五章的事实已经在报告中说明，治理策略、证据链、目录摘要、回放接口和工程测试属于本项目的后续实现。",
    ]
    for text in statements:
        p = doc.add_paragraph()
        set_paragraph_spacing(p, after=10, line=1.35, first_indent=20)
        add_inline(p, text, size=11)
    for text in ("作者签名：____________________________", "日期：2026-11-29"):
        p = doc.add_paragraph()
        set_paragraph_spacing(p, after=8, line=1.2, first_indent=0)
        add_inline(p, text, size=11)
    doc.save(str(OUT_STATEMENT))


def main() -> None:
    doc = prepare_template()
    style_document(doc)
    append_report_body(doc)
    doc.save(str(OUT_DOCX))
    build_statement()
    print(f"[OK] {OUT_DOCX}")
    print(f"[OK] {OUT_STATEMENT}")


if __name__ == "__main__":
    main()
