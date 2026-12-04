"""Build a simple, readable README.docx from the final-materials README.md."""

from __future__ import annotations

from pathlib import Path
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt, RGBColor


README = Path(__file__).resolve().parents[1] / "docs" / "README_SUBMISSION.md"
OUT = README.with_name("README_SUBMISSION.docx")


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
            p = doc.add_paragraph()
            p.paragraph_format.first_line_indent = Pt(18)
            r = p.add_run("图示：" + caption)
            set_font(r, 10, True)
            i += 1
            continue
        if line.startswith("# "):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(line[2:])
            set_font(r, 16, True)
            i += 1
            continue
        if line.startswith("## "):
            p = doc.add_paragraph()
            r = p.add_run(line[3:])
            set_font(r, 13, True)
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            i += 1
            continue
        if line.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            r = p.add_run(text_value(line[2:]))
            set_font(r)
            i += 1
            continue
        if len(line) >= 3 and line[0].isdigit() and line[1:3] == ". ":
            p = doc.add_paragraph(style="List Number")
            r = p.add_run(text_value(line[3:]))
            set_font(r)
            i += 1
            continue
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(18)
        r = p.add_run(text_value(line))
        set_font(r)
        i += 1
    doc.save(str(OUT))
    print(f"[OK] {OUT}")


if __name__ == "__main__":
    main()
