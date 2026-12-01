"""生成晨曦镇四个独立像素街区底图。

这些素材使用仓库已有像素房间的色彩语言重新绘制，保留可复现的源代码，
不依赖外部下载。Godot 运行时再叠加角色、治理道具和碰撞边界。
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw


OUT_DIR = Path(__file__).resolve().parents[1] / "godot" / "assets" / "districts"
W, H = 732, 492


def room(base: str, floor_a: str, floor_b: str, wall: str, trim: str, door_side: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGBA", (W, H), base)
    draw = ImageDraw.Draw(image)

    # 地面砖，使用 24px 的像素格形成原始房间的铺地节奏。
    floor = (24, 58, W - 25, H - 25)
    draw.rectangle(floor, fill=floor_a)
    for y in range(floor[1], floor[3] + 1, 24):
        for x in range(floor[0], floor[2] + 1, 24):
            if ((x - floor[0]) // 24 + (y - floor[1]) // 24) % 2 == 0:
                draw.rectangle((x, y, min(x + 23, floor[2]), min(y + 23, floor[3])), fill=floor_b)
    for x in range(floor[0], floor[2] + 1, 24):
        draw.line((x, floor[1], x, floor[3]), fill="#253247", width=1)
    for y in range(floor[1], floor[3] + 1, 24):
        draw.line((floor[0], y, floor[2], y), fill="#253247", width=1)

    # 原始房间式外墙与顶边。
    draw.rectangle((7, 7, W - 8, H - 8), fill=wall, outline="#0B1320", width=5)
    draw.rectangle((16, 16, W - 17, H - 17), outline=trim, width=3)
    draw.line((24, 55, W - 25, 55), fill=trim, width=3)

    # 门廊保留一段清晰的外部地面，和墙体入口对齐。
    if door_side == "bottom":
        porch = (W // 2 - 65, H - 8, W // 2 + 65, H + 31)
    else:
        porch = (W // 2 - 65, -31, W // 2 + 65, 8)
    draw.rectangle(porch, fill="#A88857", outline=trim, width=4)
    for x in range(porch[0] + 12, porch[2], 24):
        draw.line((x, porch[1] + 5, x, porch[3] - 5), fill="#F7D98E", width=2)
    return image, draw


def wall(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], accent: str, door: str | None = None) -> None:
    draw.rectangle(box, fill="#111C2A", outline="#0A101A", width=4)
    draw.rectangle((box[0] + 5, box[1] + 5, box[2] - 5, box[3] - 5), outline=accent, width=2)
    if door == "bottom":
        cx = (box[0] + box[2]) // 2
        draw.rectangle((cx - 26, box[3] - 7, cx + 26, box[3] + 2), fill="#A88857")
    if door == "top":
        cx = (box[0] + box[2]) // 2
        draw.rectangle((cx - 26, box[1] - 2, cx + 26, box[1] + 7), fill="#A88857")


def table(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, top: str, edge: str) -> None:
    draw.rectangle((x, y, x + w, y + h), fill=edge, outline="#0A101A", width=3)
    draw.rectangle((x + 6, y + 5, x + w - 6, y + h // 2), fill=top, outline="#F5D99A", width=2)
    draw.line((x + 12, y + h - 4, x + 12, y + h + 11), fill="#CFAC72", width=3)
    draw.line((x + w - 12, y + h - 4, x + w - 12, y + h + 11), fill="#CFAC72", width=3)


def bench(draw: ImageDraw.ImageDraw, x: int, y: int, accent: str) -> None:
    draw.rectangle((x, y, x + 92, y + 12), fill="#C8A66A", outline="#241A17", width=3)
    draw.rectangle((x + 5, y - 21, x + 87, y - 8), fill="#E0C07B", outline="#241A17", width=3)
    draw.line((x + 18, y + 12, x + 18, y + 28), fill=accent, width=4)
    draw.line((x + 74, y + 12, x + 74, y + 28), fill=accent, width=4)


def tree(draw: ImageDraw.ImageDraw, x: int, y: int, leaf: str, highlight: str) -> None:
    draw.rectangle((x - 5, y + 16, x + 5, y + 45), fill="#76563C", outline="#251A18", width=2)
    draw.ellipse((x - 31, y - 24, x + 8, y + 20), fill=leaf, outline="#102B2A", width=3)
    draw.ellipse((x - 6, y - 18, x + 30, y + 20), fill=highlight, outline="#102B2A", width=3)
    draw.rectangle((x - 1, y - 12, x + 5, y - 6), fill="#F4D687")


def screen(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, accent: str) -> None:
    draw.rectangle((x, y, x + w, y + h), fill="#0D1825", outline=accent, width=4)
    draw.rectangle((x + 10, y + 10, x + w - 10, y + h // 2), fill="#1E3B4A", outline="#B7F4FF", width=2)
    draw.line((x + 15, y + h - 20, x + w - 15, y + h - 20), fill=accent, width=3)
    draw.line((x + 15, y + h - 11, x + w - 40, y + h - 11), fill="#F3D27A", width=2)


def bookshelf(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, rows: int, accent: str) -> None:
    draw.rectangle((x, y, x + w, y + rows * 36 + 12), fill="#4A356A", outline="#161124", width=4)
    for row in range(rows):
        yy = y + 8 + row * 36
        draw.rectangle((x + 7, yy, x + w - 7, yy + 9), fill=accent)
        for book in range(max(1, (w - 20) // 18)):
            color = "#D5B7FF" if (book + row) % 2 == 0 else "#8D67C4"
            draw.rectangle((x + 10 + book * 18, yy - 17, x + 21 + book * 18, yy - 1), fill=color)


def server_rack(draw: ImageDraw.ImageDraw, x: int, y: int, h: int, accent: str) -> None:
    draw.rectangle((x, y, x + 32, y + h), fill="#151C26", outline="#0A101A", width=3)
    for row in range(5):
        yy = y + 14 + row * (h - 24) // 5
        draw.rectangle((x + 7, yy, x + 25, yy + 4), fill="#46515D")
        draw.rectangle((x + 8, yy + 9, x + 12, yy + 13), fill="#FFD66E")
        draw.rectangle((x + 17, yy + 9, x + 21, yy + 13), fill=accent)


def save(image: Image.Image, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    image.save(OUT_DIR / name)


def build_forum() -> None:
    image, draw = room("#173A36", "#214F43", "#2A6655", "#10251F", "#53D88A", "bottom")
    # 四面围合的关系亭台与中心喷泉，形成开放但有建筑边界的庭院。
    for box in [(42, 78, 190, 171), (542, 78, 690, 171), (42, 310, 190, 430), (542, 310, 690, 430)]:
        wall(draw, box, "#53D88A")
        draw.polygon([(box[0] - 9, box[1]), (box[2] + 9, box[1]), (box[2] - 7, box[1] - 26), (box[0] + 7, box[1] - 26)], fill="#73DDA9", outline="#122B25")
        draw.ellipse((box[0] + 55, box[1] + 43, box[0] + 88, box[1] + 76), fill="#D8FFF0")
    draw.ellipse((275, 117, 457, 299), fill="#2D6959", outline="#53D88A", width=5)
    draw.ellipse((314, 156, 418, 260), fill="#2D8291", outline="#B9FFFF", width=4)
    draw.ellipse((338, 180, 394, 236), outline="#B9FFFF", width=3)
    bench(draw, 245, 86, "#53D88A")
    bench(draw, 465, 86, "#53D88A")
    tree(draw, 247, 337, "#1B6C5A", "#35A87B")
    tree(draw, 485, 337, "#1B6C5A", "#35A87B")
    save(image, "forum_room.png")


def build_archive() -> None:
    image, draw = room("#2B1F42", "#332546", "#442E60", "#161124", "#C58CFF", "bottom")
    # L 形阅览空间，左侧书架、右侧档案柜、下侧校正桌互相分隔。
    wall(draw, (38, 76, 251, 414), "#C58CFF")
    wall(draw, (266, 76, 694, 257), "#C58CFF")
    bookshelf(draw, 61, 108, 164, 6, "#B28AE5")
    for x in (306, 395, 484, 573):
        draw.rectangle((x, 108, x + 65, 235), fill="#4F3A70", outline="#191329", width=3)
        draw.line((x + 9, 137, x + 56, 137), fill="#D8B7FF", width=6)
        draw.line((x + 9, 179, x + 56, 179), fill="#9A72CA", width=6)
    table(draw, 285, 292, 250, 64, "#B78AE9", "#3C2956")
    draw.rectangle((305, 309, 515, 329), fill="#2B1B43", outline="#DCC0FF", width=2)
    draw.rectangle((50, 438, 682, 462), fill="#241A38", outline="#C58CFF", width=3)
    screen(draw, 565, 292, 95, 68, "#C58CFF")
    save(image, "archive_room.png")


def build_relay() -> None:
    image, draw = room("#3C2A1B", "#4B321F", "#5D3B22", "#1E1714", "#FFB44D", "top")
    # 横向控制室，左侧服务器墙、右侧回放屏、中心控制台。
    wall(draw, (38, 77, 258, 417), "#FFB44D")
    wall(draw, (272, 77, 694, 417), "#FFB44D")
    for x in (63, 105, 147, 189):
        server_rack(draw, x, 133, 188, "#65E6C2")
    screen(draw, 310, 111, 100, 78, "#FFB44D")
    screen(draw, 440, 111, 100, 78, "#FFB44D")
    screen(draw, 570, 111, 92, 78, "#FFB44D")
    table(draw, 322, 275, 278, 61, "#80623A", "#202B35")
    draw.ellipse((386, 359, 464, 437), fill="#6B4B26", outline="#FFB44D", width=4)
    draw.rectangle((302, 382, 564, 427), fill="#172431", outline="#FFB44D", width=3)
    draw.line((325, 402, 460, 402), fill="#F5D37A", width=4)
    save(image, "relay_room.png")


def build_garden() -> None:
    image, draw = room("#173E3A", "#245344", "#2E6853", "#102B2A", "#52D6D0", "top")
    # 花园把建筑、户外景观和室内亭台放进同一个可行走房间边界。
    wall(draw, (233, 76, 499, 183), "#52D6D0")
    draw.polygon([(224, 76), (508, 76), (493, 50), (239, 50)], fill="#73D8CC", outline="#102B2A")
    for x in (260, 335, 410):
        draw.rectangle((x, 106, x + 48, 147), fill="#D7FFFF", outline="#52D6D0", width=2)
    draw.ellipse((240, 215, 500, 370), fill="#1E6A76", outline="#52D6D0", width=5)
    draw.ellipse((263, 231, 477, 352), fill="#3AB9C2", outline="#B4FFFF", width=3)
    bench(draw, 92, 300, "#52D6D0")
    bench(draw, 545, 300, "#52D6D0")
    for x, y in ((88, 124), (636, 124), (92, 402), (635, 402)):
        tree(draw, x, y, "#1B5E56", "#45B78B")
    for x in (190, 525):
        draw.ellipse((x, 395, x + 72, 425), fill="#2B6A54", outline="#52D6D0", width=2)
        for flower in range(5):
            draw.ellipse((x + 9 + flower * 12, 398, x + 18 + flower * 12, 407), fill="#F1D68B")
    save(image, "garden_room.png")


if __name__ == "__main__":
    build_forum()
    build_archive()
    build_relay()
    build_garden()
    print(f"generated {OUT_DIR}")
