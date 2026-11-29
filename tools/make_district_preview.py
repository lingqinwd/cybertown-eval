"""Create a contact sheet for the four generated district scenes."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "godot" / "assets" / "districts"
OUTPUT = ROOT / "district_scene_assets_preview.png"
SCENES = [
    ("forum_room_gen.png", "Forum Plaza / relationship courtyard"),
    ("archive_room_gen.png", "Memory Archive / evidence library"),
    ("relay_room_gen.png", "Evidence Relay / audit control room"),
    ("garden_room_gen.png", "Quiet Garden / degraded runtime"),
]


def main() -> None:
    cell_width, cell_height = 600, 404
    header_height = 34
    sheet = Image.new("RGB", (cell_width * 2, (cell_height + header_height) * 2), "#0d1624")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for index, (filename, title) in enumerate(SCENES):
        source = Image.open(ASSETS / filename).convert("RGB")
        image = source.resize((cell_width, cell_height), Image.Resampling.LANCZOS)
        x = 0 if index % 2 == 0 else cell_width
        y = 0 if index < 2 else cell_height + header_height
        draw.rectangle((x, y, x + cell_width, y + header_height), fill="#16263a")
        draw.text((x + 16, y + 10), title, fill="#e6f7ff", font=font)
        sheet.paste(image, (x, y + header_height))
    sheet.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
