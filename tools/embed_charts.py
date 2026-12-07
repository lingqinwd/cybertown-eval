"""Embed native OOXML charts into the report by writing chart parts directly.

Why not Word/WPS automation: Word's chart engine crashes on this machine and
WPS ignores programmatic data assignment, so both produce wrong or broken
figures. A chart part is plain XML with cached categories and values, which
Word renders as vector graphics and exports to PDF with real text.

Usage:
    python tools/embed_charts.py <in.docx> <out.docx>
"""

from __future__ import annotations

import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

from lxml import etree

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "experiments" / "figure_data_recheck_20261204.json"

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
}

INK = "1F2937"
BLUE = "4C78A8"
BLUE_LIGHT = "A9C4D8"
ORANGE = "E3A15B"
PURPLE = "8B73AD"
GRID = "D7DEE7"

FONT_XML = (
    '<a:latin typeface="Microsoft YaHei"/><a:ea typeface="Microsoft YaHei"/>'
    '<a:cs typeface="Microsoft YaHei"/>'
)


def tx_pr(size: float, *, bold: bool = False) -> str:
    """Text properties block (DrawingML) used for titles and labels."""
    weight = ' b="1"' if bold else ""
    return (
        "<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr>"
        f'<a:defRPr sz="{int(size * 100)}"{weight}>{FONT_XML}'
        f'<a:solidFill><a:srgbClr val="{INK}"/></a:solidFill>'
        "</a:defRPr></a:pPr><a:endParaRPr lang=\"zh-CN\"/></a:p></c:txPr>"
    )


def tx_pr_rot(size: float, rot_deg: int) -> str:
    """类目轴文本属性：rot 以 1/60000 度为单位，负值表示逆时针。"""
    rot = f' rot="{int(-rot_deg * 60000)}"' if rot_deg else ""
    return (
        f"<c:txPr><a:bodyPr{rot}/><a:lstStyle/><a:p><a:pPr>"
        f'<a:defRPr sz="{int(size * 100)}">{FONT_XML}'
        f'<a:solidFill><a:srgbClr val="{INK}"/></a:solidFill>'
        "</a:defRPr></a:pPr><a:endParaRPr lang=\"zh-CN\"/></a:p></c:txPr>"
    )


def series_xml(
    index: int,
    name: str,
    categories: list[str],
    values: list[float],
    color: str,
    *,
    number_format: str = "0.00",
) -> str:
    cats = "".join(
        f'<c:pt idx="{i}"><c:v>{_esc(text)}</c:v></c:pt>' for i, text in enumerate(categories)
    )
    vals = "".join(f'<c:pt idx="{i}"><c:v>{value:g}</c:v></c:pt>' for i, value in enumerate(values))
    return (
        "<c:ser>"
        f'<c:idx val="{index}"/><c:order val="{index}"/>'
        f"<c:tx><c:strRef><c:f>Sheet1!$B$1</c:f><c:strCache><c:ptCount val=\"1\"/>"
        f"<c:pt idx=\"0\"><c:v>{_esc(name)}</c:v></c:pt></c:strCache></c:strRef></c:tx>"
        f'<c:spPr><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
        '<a:ln><a:noFill/></a:ln></c:spPr>'
        '<c:invertIfNegative val="0"/>'
        "<c:dLbls>"
        f'<c:numFmt formatCode="{number_format}" sourceLinked="0"/>'
        '<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
        f"{tx_pr(8)}"
        '<c:dLblPos val="outEnd"/>'
        '<c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/>'
        '<c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/>'
        "</c:dLbls>"
        f'<c:cat><c:strRef><c:f>Sheet1!$A$2:$A${len(categories) + 1}</c:f>'
        f'<c:strCache><c:ptCount val="{len(categories)}"/>{cats}</c:strCache></c:strRef></c:cat>'
        f'<c:val><c:numRef><c:f>Sheet1!$B$2:$B${len(values) + 1}</c:f>'
        f'<c:numCache><c:formatCode>{number_format}</c:formatCode>'
        f'<c:ptCount val="{len(values)}"/>{vals}</c:numCache></c:numRef></c:val>'
        "</c:ser>"
    )


def _esc(text: str) -> str:
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def chart_xml(
    *,
    title: str | None,
    categories: list[str],
    series: list[dict],
    y_title: str,
    y_max: float,
    legend: bool,
    x_title: str | None = None,
    gap: int = 55,
    overlap: int = -8,
    axis_ids: tuple[int, int] = (5001, 5002),
    cat_rot: int = 0,
    cat_size: float = 9,
) -> bytes:
    cat_id, val_id = axis_ids
    title_block = (
        f"<c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:pPr>"
        f'<a:defRPr sz="1150" b="1">{FONT_XML}'
        f'<a:solidFill><a:srgbClr val="{INK}"/></a:solidFill></a:defRPr></a:pPr>'
        f'<a:r><a:rPr lang="zh-CN" sz="1150" b="1">{FONT_XML}</a:rPr>'
        f"<a:t>{_esc(title)}</a:t></a:r></a:p></c:rich></c:tx>"
        '<c:overlay val="0"/></c:title><c:autoTitleDeleted val="0"/>'
        if title
        else '<c:autoTitleDeleted val="1"/>'
    )
    sers = "".join(
        series_xml(i, s["name"], categories, s["values"], s["color"],
                   number_format=s.get("number_format", "0.00"))
        for i, s in enumerate(series)
    )
    legend_block = (
        f'<c:legend><c:legendPos val="t"/><c:overlay val="0"/>{tx_pr(9)}</c:legend>'
        if legend
        else ""
    )
    x_title_block = (
        f"<c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:r>"
        f'<a:rPr lang="zh-CN" sz="950">{FONT_XML}</a:rPr>'
        f"<a:t>{_esc(x_title)}</a:t></a:r></a:p></c:rich></c:tx>"
        '<c:overlay val="0"/></c:title>'
        if x_title
        else ""
    )
    grid = (
        f'<c:majorGridlines><c:spPr><a:ln w="9525"><a:solidFill>'
        f'<a:srgbClr val="{GRID}"/></a:solidFill><a:prstDash val="dash"/></a:ln></c:spPr>'
        "</c:majorGridlines>"
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<c:chartSpace xmlns:c="{NS["c"]}" xmlns:a="{NS["a"]}" xmlns:r="{NS["r"]}">'
        '<c:date1904 val="0"/><c:lang val="zh-CN"/><c:roundedCorners val="0"/>'
        "<c:chart>"
        f"{title_block}"
        "<c:plotArea><c:layout/>"
        f'<c:barChart><c:barDir val="col"/><c:grouping val="clustered"/>'
        f'<c:varyColors val="0"/>{sers}'
        f'<c:gapWidth val="{gap}"/><c:overlap val="{overlap}"/>'
        f'<c:axId val="{cat_id}"/><c:axId val="{val_id}"/></c:barChart>'
        f'<c:catAx><c:axId val="{cat_id}"/><c:scaling><c:orientation val="minMax"/></c:scaling>'
        f'<c:delete val="0"/><c:axPos val="b"/>'
        f"{x_title_block}"
        f"{tx_pr_rot(cat_size, cat_rot)}"
        f'<c:crossAx val="{val_id}"/><c:tickLblPos val="nextTo"/>'
        '<c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/>'
        '<c:lblOffset val="100"/><c:noMultiLvlLbl val="0"/></c:catAx>'
        f'<c:valAx><c:axId val="{val_id}"/><c:scaling><c:orientation val="minMax"/>'
        f'<c:max val="{y_max}"/><c:min val="0"/></c:scaling>'
        f'<c:delete val="0"/><c:axPos val="l"/>'
        '<c:majorGridlines><c:spPr><a:ln w="9525"><a:solidFill>'
        f'<a:srgbClr val="{GRID}"/></a:solidFill><a:prstDash val="dash"/></a:ln></c:spPr>'
        "</c:majorGridlines>"
        "<c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:r>"
        f'<a:rPr lang="zh-CN" sz="950">{FONT_XML}</a:rPr>'
        f"<a:t>{_esc(y_title)}</a:t></a:r></a:p></c:rich></c:tx><c:overlay val=\"0\"/></c:title>"
        f'<c:numFmt formatCode="0" sourceLinked="0"/><c:majorTickMark val="none"/>'
        '<c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/>'
        '<c:spPr><a:ln><a:noFill/></a:ln></c:spPr>'
        f'{tx_pr(9)}<c:crossAx val="{cat_id}"/><c:crosses val="autoZero"/>'
        '<c:crossBetween val="between"/></c:valAx>'
        '<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
        "</c:plotArea>"
        f"{legend_block}"
        '<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart>'
        '<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
        f"{tx_pr(9)}"
        "</c:chartSpace>"
    ).encode("utf-8")


def drawing_xml(rel_id: str, cx: int, cy: int, doc_id: int) -> str:
    return (
        "<w:drawing>"
        '<wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{doc_id}" name="Chart {doc_id}"/><wp:cNvGraphicFramePr/>'
        f'<a:graphic xmlns:a="{NS["a"]}">'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
        f'<c:chart xmlns:c="{NS["c"]}" xmlns:r="{NS["r"]}" r:id="{rel_id}"/>'
        "</a:graphicData></a:graphic></wp:inline></w:drawing>"
    )


def build_specs(data: dict) -> list[dict]:
    lat = list(data["formal_latency"].items())
    cats = [key.replace("\n", " ") for key, _ in lat]
    short_cats = ["本地\nQwen", "本地\nDS", "H100\nQ3", "H100\nDS", "H100\nQ", "AUP\nQwen", "AUP\nDS"]

    off = [(entry["off"]["mean"] or 0) / 1000 for _, entry in lat]
    on = [(entry["on"]["mean"] or 0) / 1000 for _, entry in lat]

    rec = list(data["formal_recall"].items())
    fact_on = [(entry["fact"]["on"]["rate"] or 0) * 100 for _, entry in rec]
    fact_off = [(entry["fact"]["off"]["rate"] or 0) * 100 for _, entry in rec]
    rec_on = [(entry["memory_nonzero"]["on"]["rate"] or 0) * 100 for _, entry in rec]
    rec_off = [(entry["memory_nonzero"]["off"]["rate"] or 0) * 100 for _, entry in rec]

    gov = data["action_governance"]
    gov_cats = ["提议总数", "规则拦截", "合法采纳"]
    gov_off = [gov["off"]["proposals"], gov["off"]["blocked"], gov["off"]["accepted"]]
    gov_on = [gov["on"]["proposals"], gov["on"]["blocked"], gov["on"]["accepted"]]

    cases = data["memory_threshold"]["cases"]
    th_cats = [str(case["credibility"]) for case in cases]
    th_vals = [case["prompt_chars"] for case in cases]

    return [
        {
            "title": None,
            "categories": cats,
            "series": [
                {"name": "记忆关", "values": off, "color": BLUE_LIGHT},
                {"name": "记忆开", "values": on, "color": BLUE},
            ],
            "y_title": "总延迟均值（秒）",
            "y_max": 10,
            "legend": True,
        },
        {
            "title": "跨轮事实命中",
            "categories": short_cats,
            "series": [
                {"name": "记忆关", "values": fact_off, "color": BLUE_LIGHT, "number_format": "0"},
                {"name": "记忆开", "values": fact_on, "color": BLUE, "number_format": "0"},
            ],
            "y_title": "命中率（%）",
            "y_max": 108,
            "legend": True,
            "cat_rot": 0,
        },
        {
            "title": "后端召回非零率",
            "categories": short_cats,
            "series": [
                {"name": "记忆关", "values": rec_off, "color": BLUE_LIGHT, "number_format": "0"},
                {"name": "记忆开", "values": rec_on, "color": PURPLE, "number_format": "0"},
            ],
            "y_title": "非零率（%）",
            "y_max": 60,
            "legend": True,
            "cat_rot": 0,
        },
        {
            "title": None,
            "categories": gov_cats,
            "series": [
                {"name": "动作提议关", "values": gov_off, "color": BLUE_LIGHT, "number_format": "0"},
                {"name": "动作提议开", "values": gov_on, "color": ORANGE, "number_format": "0"},
            ],
            "y_title": "次数（历史 A/B 原始 CSV）",
            "y_max": 16.5,
            "legend": True,
        },
        {
            "title": None,
            "categories": th_cats,
            "series": [
                {"name": "记忆片段", "values": th_vals, "color": BLUE_LIGHT, "number_format": "0"},
            ],
            "y_title": "进入提示词的记忆片段总长度（字符）",
            "y_max": 220,
            "legend": False,
            "x_title": "可信度（阈值 = 0.50）",
        },
    ]


def main(source: str, target: str) -> None:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    specs = build_specs(data)

    work = Path(target).with_suffix(".work")
    if work.exists():
        shutil.rmtree(work)
    with zipfile.ZipFile(source) as archive:
        archive.extractall(work)

    document = (work / "word" / "document.xml").read_text(encoding="utf-8")
    rels = (work / "word" / "_rels" / "document.xml.rels").read_text(encoding="utf-8")
    types = (work / "[Content_Types].xml").read_text(encoding="utf-8")

    drawings = list(re.finditer(r"<w:drawing>.*?</w:drawing>", document, re.S))
    if len(drawings) < 13:
        raise SystemExit(f"drawing 数量异常: {len(drawings)}")

    # 图 2 拆成上下两栏（两张图表），其余三张一对一
    plan = [(0, [0]), (1, [1, 2]), (2, [3]), (3, [4])]
    extents = []
    for match in drawings[:4]:
        ext = re.search(r'<wp:extent cx="(\d+)" cy="(\d+)"', match.group(0))
        extents.append((int(ext.group(1)), int(ext.group(2))))

    # 先把占位符替换成标记，避免偏移计算
    markers = [""] * len(plan)
    # 从后往前替换，保证前面 drawing 的偏移量不失效
    for figure_index in sorted(range(len(plan)), reverse=True):
        start, end = drawings[figure_index].span()
        marker = f"@@FIGURE{figure_index}@@"
        markers[figure_index] = marker
        document = document[:start] + marker + document[end:]

    rel_id_start = 900
    chart_number = 1
    for marker_index, (figure_index, chart_indexes) in enumerate(plan):
        rel_ids = []
        for offset, spec_index in enumerate(chart_indexes):
            rel_id = f"rId{rel_id_start + chart_number - 1}"
            rel_ids.append(rel_id)
            chart_name = f"chart{chart_number}.xml"
            xml = chart_xml(**specs[spec_index], axis_ids=(5001 + chart_number * 10, 5002 + chart_number * 10))
            (work / "word" / "charts").mkdir(parents=True, exist_ok=True)
            (work / "word" / "charts" / chart_name).write_bytes(xml)
            rels = rels.replace(
                "</Relationships>",
                f'<Relationship Id="{rel_id}" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart" '
                f'Target="charts/{chart_name}"/></Relationships>',
            )
            types = types.replace(
                "</Types>",
                f'<Override PartName="/word/charts/{chart_name}" '
                'ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/></Types>',
            )
            chart_number += 1

        width, height = extents[figure_index]
        if len(rel_ids) == 1:
            replacement = drawing_xml(rel_ids[0], width, height, 100 + marker_index)
        else:
            panel_height = (height - 35 * 9525) // 2
            replacement = (
                f"{drawing_xml(rel_ids[0], width, panel_height, 100 + marker_index)}"
                "</w:r></w:p><w:p><w:pPr><w:jc w:val=\"center\"/>"
                '<w:spacing w:before="0" w:after="0"/>'
                f"<w:rPr><w:noProof/></w:rPr></w:pPr><w:r><w:rPr><w:noProof/></w:rPr>"
                f"{drawing_xml(rel_ids[1], width, panel_height, 200 + marker_index)}"
            )
        document = document.replace(markers[marker_index], replacement)

    (work / "word" / "document.xml").write_text(document, encoding="utf-8")
    (work / "word" / "_rels" / "document.xml.rels").write_text(rels, encoding="utf-8")
    (work / "[Content_Types].xml").write_text(types, encoding="utf-8")

    out = Path(target)
    if out.exists():
        out.unlink()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in work.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(work).as_posix())
    shutil.rmtree(work)
    print(f"[OK] {target}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
