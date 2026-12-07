"""Embed the report's figures at their native pixel size into the exported PDF.

Word's PDF export resamples every picture to roughly 200 ppi, which is below
what the course deliverable needs for high-dpi printing. This script keeps the
Word layout (and therefore the page breaks, the self-check page and the
reference formatting) and only replaces the image streams with the original
files referenced by the report source, so each figure keeps its full pixel
count.

Usage:
    python tools/embed_native_images.py <word-export.pdf> <out.pdf>
"""

from __future__ import annotations

import zlib
from pathlib import Path

from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import IndirectObject, NameObject, NumberObject

REPO = Path(__file__).resolve().parents[1]
REPORT_MD = REPO / "docs" / "PRACTICE_B_REPORT_V2.md"
SIGNATURE = REPO / "docs" / "images" / "signature_handwritten.png"


CHARTS = {
    "fig2_memory_latency_recheck.png",
    "fig3_cross_turn_recall_recheck.png",
    "fig4_action_governance_recheck.png",
    "fig5_memory_threshold_recheck.png",
}


def report_images() -> list[Path]:
    """Report figures in document order, as referenced by the markdown source."""
    paths: list[Path] = []
    for line in REPORT_MD.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("!["):
            continue
        start, end = line.find("](") , line.rfind(")")
        if start < 0 or end < 0:
            continue
        target = line[start + 2:end].strip()
        candidate = REPO / target
        if not candidate.exists():
            candidate = REPO / "docs" / Path(target).name
        if candidate.name in CHARTS:
            continue
        paths.append(candidate)
    return paths


def image_objects(reader: PdfReader):
    """Yield (page number, stream object) for each image, in document order."""
    seen: set[int] = set()
    for page_number, page in enumerate(reader.pages, start=1):
        xobjects = page.get("/Resources", {}).get("/XObject")
        if not xobjects:
            continue
        for ref in xobjects.get_object().values():
            stream = ref.get_object()
            if stream.get("/Subtype") != "/Image":
                continue
            key = ref.idnum if isinstance(ref, IndirectObject) else id(stream)
            if key in seen:
                continue
            seen.add(key)
            yield page_number, stream


def replace(stream, path: Path) -> None:
    image = Image.open(path)
    width, height = image.size
    previous = int(stream["/Width"]), int(stream["/Height"])
    if abs(width / height - previous[0] / previous[1]) >= 0.02:
        raise SystemExit(f"aspect mismatch: {path.name} {width}x{height} vs {previous}")

    if path.suffix.lower() in {".jpg", ".jpeg"}:
        data = path.read_bytes()
        stream[NameObject("/Filter")] = NameObject("/DCTDecode")
    else:
        data = zlib.compress(image.convert("RGB").tobytes(), 6)
        stream[NameObject("/Filter")] = NameObject("/FlateDecode")

    stream[NameObject("/Width")] = NumberObject(width)
    stream[NameObject("/Height")] = NumberObject(height)
    stream[NameObject("/ColorSpace")] = NameObject("/DeviceRGB")
    stream[NameObject("/BitsPerComponent")] = NumberObject(8)
    stream._data = data
    stream[NameObject("/Length")] = NumberObject(len(data))


def main(source: str, target: str) -> None:
    reader = PdfReader(source)
    objects = list(image_objects(reader))
    paths = report_images()
    if len(objects) == len(paths) + 1 and SIGNATURE.exists():
        paths.append(SIGNATURE)
    if len(objects) != len(paths):
        raise SystemExit(f"image count mismatch: pdf {len(objects)} vs source {len(paths)}")

    for (page_number, stream), path in zip(objects, paths):
        replace(stream, path)
        print(f"[OK] page {page_number}: {path.name}")

    writer = PdfWriter()
    writer.append(reader)
    with open(target, "wb") as handle:
        writer.write(handle)
    print(f"[OK] {target}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
