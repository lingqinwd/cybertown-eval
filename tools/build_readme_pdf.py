"""Build a simple, readable README.docx from the final-materials README.md."""

from __future__ import annotations

from pathlib import Path
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt, RGBColor
from docx.opc.constants import RELATIONSHIP_TYPE as RT


REPO = Path(__file__).resolve().parents[1]
# The PDF is generated from the repository's canonical README so the source
# and rendered submission document cannot diverge.
README = REPO / "README.md"
OUT = REPO / "docs" / "README_SUBMISSION_A4.docx"


def set_font(run: object, size: float = 10.5, bold: bool = False) -> None:
    run.font.name = "Times New Roman"
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(size)
    run.bold = bold


def shade(cell: object, color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    node = OxmlElement("w:shd")
    node.set(qn("w:fill"), color)
    tc_pr.append(node)


def text_value(line: str) -> str:
    return re.sub(r"\*\*|`", "", line)


def add_hyperlink(paragraph: object, label: str, target: str, *, size: float = 10.5) -> None:
    """Add a clickable external or same-document hyperlink."""
    hyperlink = OxmlElement("w:hyperlink")
    if target.startswith("#"):
        hyperlink.set(qn("w:anchor"), target[1:])
    else:
        relationship = paragraph.part.relate_to(target, RT.HYPERLINK, is_external=True)
        hyperlink.set(qn("r:id"), relationship)
    run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    size_node = OxmlElement("w:sz")
    size_node.set(qn("w:val"), str(round(size * 2)))
    r_pr.extend([color, underline, size_node])
    run.append(r_pr)
    text = OxmlElement("w:t")
    text.text = label
    run.append(text)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def resolve_target(target: str) -> str:
    """锚点转 ASCII 书签；仓库内相对路径转 GitHub 地址；外链原样返回。"""
    target = target.strip()
    if target.startswith("#"):
        return "#" + anchor_name(target[1:])
    if re.match(r"^[a-z]+://", target) or target.startswith("mailto:"):
        return target
    return REPO_URL + target.lstrip("./")


def add_markdown_text(paragraph: object, text: str, *, size: float = 10.5) -> None:
    """Render ordinary Markdown links as clickable Word runs."""
    cursor = 0
    for match in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", text):
        if match.start() > cursor:
            run = paragraph.add_run(text_value(text[cursor:match.start()]))
            set_font(run, size)
        add_hyperlink(paragraph, match.group(1), resolve_target(match.group(2)), size=size)
        cursor = match.end()
    if cursor < len(text):
        run = paragraph.add_run(text_value(text[cursor:]))
        set_font(run, size)


def resolve_image(relative: str) -> Path | None:
    path = (REPO / relative).resolve()
    return path if path.exists() and path.is_file() else None


def add_table(doc: Document, lines: list[str]) -> None:
    rows = []
    for line in lines:
        cells = [text_value(c.strip()) for c in line.strip().strip("|").split("|")]
        if cells and not all(re.fullmatch(r":?-{2,}:?", c or "-") for c in cells):
            rows.append(cells)
    if not rows:
        return
    table = doc.add_table(rows=len(rows), cols=max(len(row) for row in rows))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            if r == 0:
                shade(cell, "1F3352")
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if r == 0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(1)
            run = p.add_run(value)
            set_font(run, 8.5, r == 0)
            if r == 0:
                run.font.color.rgb = RGBColor(255, 255, 255)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_bookmark(paragraph: object, name: str, bid: int) -> None:
    """给标题加书签，使导航栏里的 #锚点 链接在 docx 与 PDF 中都能跳转。"""
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(bid))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(bid))
    paragraph._p.insert(0, start)
    paragraph._p.append(end)


REPO_URL = "https://github.com/lingqinwd/cybertown-eval/blob/main/"
ANCHORS: dict[str, str] = {}


def anchor_name(text: str) -> str:
    """把标题文字映射为稳定的 ASCII 书签名。"""
    key = text.strip()
    if key not in ANCHORS:
        ANCHORS[key] = f"bm{len(ANCHORS) + 1}"
    return ANCHORS[key]


def bookmark_id(text: str) -> int:
    return len(ANCHORS) + 1


def main() -> None:
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.25
    lines = README.read_text(encoding="utf-8").splitlines()
    in_code = False
    code_lines: list[str] = []
    i = 0
    while i < len(lines):
        raw = lines[i]
        if raw.strip().startswith("```"):
            if in_code:
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Pt(12)
                p.paragraph_format.space_after = Pt(5)
                for code in code_lines:
                    r = p.add_run(code + "\n")
                    set_font(r, 8.7)
                    r.font.name = "Consolas"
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
        line = raw.strip()
        if not line:
            i += 1
            continue
        if line.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            add_table(doc, table_lines)
            continue
        if line.startswith("!["):
            match = re.match(r"!\[([^\]]+)\]\(([^)]+)\)", line)
            caption = match.group(1) if match else text_value(line)
            image_path = resolve_image(match.group(2)) if match else None
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(3)
            if image_path is not None:
                p.add_run().add_picture(str(image_path), width=Inches(5.95))
            else:
                r = p.add_run("图示：" + caption)
                set_font(r, 10, True)
            i += 1
            continue
        if line.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_bookmark(p, anchor_name(text_value(line[2:]).strip()), bookmark_id(line))
            r = p.add_run(line[2:])
            set_font(r, 16, True)
            i += 1
            continue
        if line.startswith("## "):
            p = doc.add_paragraph()
            add_bookmark(p, anchor_name(text_value(line[3:]).strip()), bookmark_id(line))
            r = p.add_run(line[3:])
            set_font(r, 13, True)
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            i += 1
            continue
        if line.startswith("### "):
            p = doc.add_paragraph()
            add_bookmark(p, anchor_name(text_value(line[4:]).strip()), bookmark_id(line))
            r = p.add_run(line[4:])
            set_font(r, 11.5, True)
            p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.space_after = Pt(2)
            i += 1
            continue
        if line.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            add_markdown_text(p, line[2:])
            i += 1
            continue
        if len(line) >= 3 and line[0].isdigit() and line[1:3] == ". ":
            p = doc.add_paragraph(style="List Number")
            add_markdown_text(p, line[3:])
            i += 1
            continue
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(18)
        add_markdown_text(p, line)
        i += 1
    doc.save(str(OUT))
    print(f"[OK] {OUT}")


if __name__ == "__main__":
    main()
