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
SIGNATURE_IMAGE = IMAGE_DIR / "signature_handwritten.png"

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
    for index, section in enumerate(doc.sections):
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
        style.font.color.rgb = RGBColor.from_string(NAVY)
        style.paragraph_format.space_before = Pt(14 if level == 1 else 10)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True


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
    replace_para_text(doc.paragraphs[4], "学号：S202688029", size=11)
    replace_para_text(doc.paragraphs[5], "姓名：陈志远", size=11)
    replace_para_text(doc.paragraphs[6], "学院：计算机学院", size=11)
    replace_para_text(doc.paragraphs[7], "专业：计算机科学与技术", size=11)
    replace_para_text(doc.paragraphs[8], "类型：实践", size=11)
    replace_para_text(doc.paragraphs[9], "正文字数：约 4,900 字", size=11)
    replace_para_text(doc.paragraphs[10], "开源档位：系统级", size=11)
    replace_para_text(doc.paragraphs[11], "仓库链接：https://github.com/lingqinwd/cybertown-eval", size=10)
    replace_para_text(doc.paragraphs[12], "提交日期：2026-12-05", size=11)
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
    scores = ["9", "24", "15", "14", "13", "18", "93"]
    for row, score in zip(range(1, 7), scores):
        replace_para_text(score_table.cell(row, 2).paragraphs[0], score, size=10.5)
        score_table.cell(row, 2).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    replace_para_text(doc.paragraphs[20], "我认为最可能被扣分的地方是：外部独立运行记录尚未形成标准化第三方复现证据", size=10.5)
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
        if stripped.startswith("作者签名："):
            p = doc.add_paragraph()
            set_paragraph_spacing(p, after=8, line=1.2, first_indent=0)
            add_inline(p, "作者签名：", size=11)
            if SIGNATURE_IMAGE.exists():
                p.add_run().add_picture(str(SIGNATURE_IMAGE), width=Inches(1.45))
            add_inline(p, "　日期：2026-12-05", size=11)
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
            if title.startswith("7 "):
                doc.add_page_break()
            if level == 1:
                i += 1
                continue
            if title.startswith("3.4 异构算力下的治理一致性"):
                doc.add_page_break()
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
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_inline(p, "姓名：陈志远    学号：S202688029", size=11)
    statements = [
        "AI 生成内容占全文比例（估计）：14%",
        "使用 AI 生成图表：☑ 是（辅助构图、版式草图和图表脚本，数据由原始 CSV/JSON 计算）",
        "开源档位自评：☑ 系统级",
        "诚信声明：本报告的分析、结论与对策由本人独立完成，实验数据、引用、代码、图表和部署记录均由本人核验；未使用 AI 伪造实验数据、外部用户记录或未完成的运行结果。如有不实，愿承担学术不端责任。",
        "本人使用生成式人工智能工具辅助资料整理、代码审查、接口测试、部署命令整理、报告结构组织和图示草图。最终的三个创新点、实验口径、数据选择、边界判断和提交责任由作者承担。参考 Datawhale HelloAgents 第十五章的内容在正文中标明来源，项目新增的小镇目录、治理策略、证据链、回放接口、实验脚本和部署整理由本项目实现。",
    ]
    for text in statements:
        p = doc.add_paragraph()
        set_paragraph_spacing(p, after=10, line=1.35, first_indent=20)
        add_inline(p, text, size=11)
    log_rows = [
        ["环节", "工具与版本", "用途", "提示词要点", "采纳程度", "人工核验方式"],
        ["前期检索", "ChatGPT，2026-12", "梳理多智能体、记忆与治理文献线索", "围绕赛博小镇的机制和证据组织检索词", "仅作线索", "逐条核对原文与项目相关性"],
        ["代码与实验", "ChatGPT + Python", "审查接口、测试、矩阵汇总与图表脚本", "固定样本、重复次数、指标定义和哈希", "采用可复核脚本", "运行 pytest、核对 CSV/JSON 和日志"],
        ["图示与排版", "图像生成模型 + Matplotlib + Word", "辅助构图、图表和文档版式", "保留目录关系和四个街区语义，图表只使用实测数据", "采用构图并人工重绘", "逐图检查数据、文字和渲染页面"],
        ["仓库与交付", "ChatGPT + PowerShell", "整理 README、部署说明和提交包", "统一入口、版本、证据路径与链接", "采用整理结果", "检查仓库入口、依赖、视频和 ZIP 内容"],
    ]
    table = doc.add_table(rows=len(log_rows), cols=6)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for r, row in enumerate(log_rows):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            set_cell_padding(cell, top=60, start=60, bottom=60, end=60)
            if r == 0:
                set_cell_shading(cell, NAVY)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if r == 0 else WD_ALIGN_PARAGRAPH.LEFT
            set_paragraph_spacing(p, after=1, line=1.05)
            add_inline(p, value, size=8.2)
            if r == 0:
                for run in p.runs:
                    run.font.color.rgb = RGBColor(255, 255, 255)
                    run.bold = True
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    p = doc.add_paragraph()
    set_paragraph_spacing(p, after=8, line=1.2, first_indent=0)
    if SIGNATURE_IMAGE.exists():
        add_inline(p, "作者签名：", size=11)
        p.add_run().add_picture(str(SIGNATURE_IMAGE), width=Inches(1.7))
    else:
        add_inline(p, "作者签名：____________________________（待本人手写签名）", size=11)
    for text in ("日期：2026-12-05",):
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
