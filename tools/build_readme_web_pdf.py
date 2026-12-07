"""Render README.md as a single, web-page-style PDF (one long page).

This reproduces the look of a browser print of the GitHub README page: one
continuous page about 980 CSS px wide, GitHub typography, and clickable links.

Usage:
    python tools/build_readme_web_pdf.py <out.pdf>

Requires Microsoft Edge for the HTML -> PDF step.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

REPO = Path(__file__).resolve().parents[1]
README = REPO / "README.md"
EDGE_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]

CSS = """
@page { size: 980px 8100px; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #ffffff; }
body {
  font-family: "Microsoft YaHei", "PingFang SC", -apple-system, "Segoe UI", sans-serif;
  font-size: 16px; line-height: 1.55; color: #1f2328;
  width: 980px; padding: 32px 45px 40px 45px;
}
h1 { font-size: 30px; line-height: 1.25; margin: 0 0 16px; padding-bottom: 8px; border-bottom: 1px solid #d8dee4; }
h2 { font-size: 22px; margin: 28px 0 12px; padding-bottom: 6px; border-bottom: 1px solid #d8dee4; }
h3 { font-size: 18px; margin: 22px 0 10px; }
p { margin: 0 0 14px; }
ul, ol { margin: 0 0 14px; padding-left: 26px; }
li { margin: 4px 0; }
a { color: #0969da; text-decoration: none; }
code { font-family: Consolas, "Courier New", monospace; font-size: 13.5px;
       background: #f6f8fa; padding: 1px 5px; border-radius: 4px; }
pre { background: #f6f8fa; border-radius: 6px; padding: 12px 14px; overflow: hidden; }
pre code { background: none; padding: 0; font-size: 13px; line-height: 1.45; }
img { max-width: 100%; display: block; margin: 12px auto; }
table { border-collapse: collapse; margin: 12px 0 16px; font-size: 14px; width: 100%; }
th, td { border: 1px solid #d0d7de; padding: 6px 10px; text-align: left; }
th { background: #f6f8fa; font-weight: 600; }
hr { border: 0; border-top: 1px solid #d8dee4; margin: 20px 0; }
"""

HTML = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>赛博小镇 README</title>
<style>{css}</style></head>
<body>
{body}
</body></html>
"""


def to_html() -> str:
    text = README.read_text(encoding="utf-8")
    body = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "sane_lists", "toc", "attr_list"],
        extension_configs={"toc": {"slugify": lambda value, _: value.strip().lower().replace(" ", "-")}},
    )
    return HTML.format(css=CSS, body=body)


def find_edge() -> Path:
    for path in EDGE_CANDIDATES:
        if path.exists():
            return path
    raise SystemExit("Microsoft Edge not found")


def compress_images(path: str, quality: int = 90) -> None:
    """把浏览器输出的无损图像转成 JPEG，控制 PDF 体积（1920x1080 保留原像素）。"""
    import io

    from PIL import Image
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import NameObject, NumberObject

    reader = PdfReader(path)
    replaced = 0
    for page in reader.pages:
        xobjects = page.get("/Resources", {}).get("/XObject")
        if not xobjects:
            continue
        for ref in xobjects.get_object().values():
            stream = ref.get_object()
            if stream.get("/Subtype") != "/Image" or stream.get("/Filter") != "/FlateDecode":
                continue
            width, height = int(stream["/Width"]), int(stream["/Height"])
            raw = stream.get_data()[: width * height * 3]
            image = Image.frombytes("RGB", (width, height), raw)
            buffer = io.BytesIO()
            image.save(buffer, format="JPEG", quality=quality, subsampling=0, optimize=True)
            data = buffer.getvalue()
            stream[NameObject("/Filter")] = NameObject("/DCTDecode")
            stream[NameObject("/ColorSpace")] = NameObject("/DeviceRGB")
            stream[NameObject("/BitsPerComponent")] = NumberObject(8)
            stream._data = data
            stream[NameObject("/Length")] = NumberObject(len(data))
            replaced += 1

    writer = PdfWriter()
    writer.append(reader)
    with open(path, "wb") as handle:
        writer.write(handle)
    print(f"[OK] 压缩图像 {replaced} 张")


def main(target: str) -> None:
    edge = find_edge()
    # HTML 必须放在仓库目录里，README 里的相对图片路径才能被浏览器解析
    html_path = REPO / "_readme_print.html"
    html_path.write_text(to_html(), encoding="utf-8")
    try:
        subprocess.run(
            [
                str(edge),
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                "--run-all-compositor-stages-before-draw",
                "--virtual-time-budget=8000",
                f"--print-to-pdf={target}",
                html_path.as_uri(),
            ],
            check=True,
        )
    finally:
        html_path.unlink(missing_ok=True)
    compress_images(target)
    print(f"[OK] {target}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
