#!/usr/bin/env python3
"""Build deterministic GB-style sprites from generated reference sheets.

The image generation outputs are art-direction sources, not runtime assets. This
script crops the selected sheet, flood-fills the flat-ish background out, snaps
the remaining subject to the project's GB+ tones, and writes compact JSON
arrays that the terminal game can load without Pillow at runtime.
"""
from __future__ import annotations

import json
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
CREATURE_SRC = ROOT / "assets/gb/reference/famulos-front-back-reference.png"
HUMAN_SRC = ROOT / "assets/gb/reference/characters-npcs-reference.png"
TILE_SRC = ROOT / "assets/gb/reference/tiles-ui-reference.png"
TITLE_SRC = ROOT / "assets/gb/reference/title-screen-reference.png"
TRAINER_SRC = ROOT / "assets/gb/reference/trainers-battle-reference.png"
OUT_JSON = ROOT / "assets/gb/generated/gb_sprites.json"
OUT_PREVIEW = ROOT / "assets/gb/generated/famulos-runtime-preview.png"
OUT_HUMAN_PREVIEW = ROOT / "assets/gb/generated/humans-runtime-preview.png"
OUT_TILE_PREVIEW = ROOT / "assets/gb/generated/tiles-runtime-preview.png"
OUT_TITLE_PREVIEW = ROOT / "assets/gb/generated/title-screen-runtime-preview.png"
OUT_TRAINER_PREVIEW = ROOT / "assets/gb/generated/trainers-battle-runtime-preview.png"

PAL = [
    (190, 216, 84),
    (155, 188, 15),
    (112, 152, 28),
    (48, 98, 48),
    (15, 56, 15),
]

SPECIES = ["flamur", "ondin", "ratin", "frondi", "brasar", "rocan"]
HUMANS = ["player", "rival", "prof", "mom", "shop", "leader", "miner", "static"]
TRAINERS = ["player", "rival", "prof", "leader", "miner", "shop"]
# The generated sheet stores the first side pose facing screen-right and the
# last side pose facing screen-left, so map runtime directions explicitly.
POSE_COLS = {"down": 0, "up": 1, "left": 4, "right": 2}

TILE_CELLS = {
    # top generated 10x5 tile/reference grid
    "grass": (0, 0),
    "flower": (1, 0),
    "tall_grass": (2, 0),
    "path": (3, 0),
    "water": (6, 0),
    "water_a": (7, 0),
    "tree": (0, 1),
    "cave": (8, 1),
    "roof_t": (0, 2),
    "roof_tl": (1, 2),
    "roof_tr": (2, 2),
    "wall": (3, 2),
    "window": (4, 2),
    "door": (5, 2),
    "sign": (6, 2),
    "fence": (8, 2),
    "wall_in": (0, 3),
    "floor": (1, 3),
    "rug": (2, 3),
    "bed_top": (4, 3),
    "table": (5, 3),
    "chair": (6, 3),
    "shelf": (7, 3),
    "tv": (8, 3),
    "stairs": (9, 3),
}

CURATED_RUNTIME_TILES = {
    "grass": [
        "11111111",
        "11011121",
        "11111111",
        "21110111",
        "11111111",
        "11121101",
        "10111111",
        "11111121",
    ],
    "tall_grass": [
        "10212012",
        "12323221",
        "23434322",
        "12323221",
        "10212012",
        "12323221",
        "23434322",
        "12323221",
    ],
    "path": [
        "11111111",
        "12212212",
        "11221221",
        "11122111",
        "11111211",
        "12212212",
        "11221221",
        "11111111",
    ],
    "water": [
        "22222222",
        "21122112",
        "12211221",
        "22222222",
        "22222222",
        "21122112",
        "12211221",
        "22222222",
    ],
    "water_a": [
        "22222222",
        "12211221",
        "21122112",
        "22222222",
        "22222222",
        "12211221",
        "21122112",
        "22222222",
    ],
    "tree": [
        "02344320",
        "23433342",
        "34323343",
        "43222334",
        "34323343",
        "23433342",
        "00244200",
        "00244200",
    ],
    "flower": [
        "00000000",
        "00044000",
        "00422400",
        "04204240",
        "00422400",
        "00044000",
        "00200000",
        "00220000",
    ],
    "fence": [
        "00044000",
        "44444444",
        "00044000",
        "00044000",
        "44444444",
        "00044000",
        "00044000",
        "00000000",
    ],
    "sign": [
        "00000000",
        "04444440",
        "04212140",
        "04444440",
        "04212140",
        "00040000",
        "00040000",
        "00444000",
    ],
    "roof_tl": [
        "00000044",
        "00000444",
        "00004433",
        "00044332",
        "00443322",
        "04433222",
        "44322224",
        "43222234",
    ],
    "roof_t": [
        "44444444",
        "43333334",
        "33333333",
        "32332323",
        "33333333",
        "33233233",
        "33333333",
        "43434343",
    ],
    "roof_tr": [
        "44000000",
        "44400000",
        "33440000",
        "23344000",
        "22334400",
        "22233440",
        "42222344",
        "43222234",
    ],
    "wall": [
        "44444444",
        "41111114",
        "41121114",
        "41111114",
        "41111114",
        "41121114",
        "41111114",
        "44444444",
    ],
    "window": [
        "44444444",
        "40222204",
        "42333324",
        "42322324",
        "42322324",
        "42333324",
        "40222204",
        "44444444",
    ],
    "door": [
        "44444444",
        "40000004",
        "40111104",
        "40133104",
        "40133104",
        "40130104",
        "40133104",
        "44444444",
    ],
    "wall_door_l": [
        "44444444",
        "41100004",
        "41000004",
        "41000004",
        "41000004",
        "41000004",
        "41000004",
        "44000004",
    ],
    "wall_door_r": [
        "44444444",
        "40000114",
        "40000014",
        "40000014",
        "40000014",
        "40000014",
        "40000014",
        "40000044",
    ],
    "floor": [
        "11111111",
        "11101111",
        "11211111",
        "11111101",
        "11112111",
        "10111111",
        "11111121",
        "11111111",
    ],
    "rug": [
        "43434343",
        "32323232",
        "22332233",
        "33223322",
        "22332233",
        "33223322",
        "32323232",
        "43434343",
    ],
    "wall_in": [
        "44444444",
        "41313131",
        "44444444",
        "13131314",
        "44444444",
        "41313131",
        "44444444",
        "13131314",
    ],
    "bed_top": [
        "44444444",
        "41222214",
        "41222214",
        "41111114",
        "40000004",
        "40222204",
        "40222204",
        "40222204",
    ],
    "bed_bot": [
        "40222204",
        "40222204",
        "40222204",
        "40222204",
        "40222204",
        "40222204",
        "40000004",
        "44444444",
    ],
    "tv": [
        "44444444",
        "43333334",
        "43111134",
        "43122134",
        "43122134",
        "43111134",
        "43333334",
        "44444444",
    ],
    "shelf": [
        "44444444",
        "40303034",
        "44444444",
        "40303034",
        "44444444",
        "40303034",
        "44444444",
        "44444444",
    ],
    "stairs": [
        "44444444",
        "30000000",
        "44333333",
        "30000000",
        "44333333",
        "30000000",
        "44333333",
        "30000000",
    ],
    "cave": [
        "33333333",
        "34333343",
        "33434334",
        "43343343",
        "33433343",
        "34334334",
        "33433433",
        "33343343",
    ],
    "table": [
        "00000000",
        "04444440",
        "04333340",
        "04322340",
        "04333340",
        "04444440",
        "00400400",
        "00400400",
    ],
    "chair": [
        "00000000",
        "00444400",
        "00433400",
        "00433400",
        "00444400",
        "00044000",
        "00044000",
        "00444400",
    ],
}

GENERATED_STYLE_TILE_OVERRIDES = {
    "grass": [
        "11111111",
        "11121111",
        "11111111",
        "21111112",
        "11111111",
        "11112111",
        "11111111",
        "11211111",
    ],
    "tall_grass": [
        "10310310",
        "13323331",
        "12322321",
        "11222211",
        "10310310",
        "13323331",
        "12322321",
        "11222211",
    ],
    "path": [
        "00000000",
        "00100100",
        "01000010",
        "00010000",
        "00000100",
        "01000010",
        "00100100",
        "00000000",
    ],
    "water": [
        "33333333",
        "32213221",
        "33122133",
        "33333333",
        "33333333",
        "32213221",
        "33122133",
        "33333333",
    ],
    "water_a": [
        "33333333",
        "33122133",
        "32213221",
        "33333333",
        "33333333",
        "33122133",
        "32213221",
        "33333333",
    ],
    "tree": [
        "00344300",
        "03423340",
        "34222234",
        "43211223",
        "42112223",
        "34233234",
        "00344300",
        "00033000",
    ],
    "flower": [
        "00000000",
        "00040000",
        "00424000",
        "04212400",
        "00424000",
        "00040000",
        "00130000",
        "00110000",
    ],
    "fence": [
        "03003003",
        "34434434",
        "23323323",
        "03003003",
        "34434434",
        "23323323",
        "03003003",
        "00000000",
    ],
    "sign": [
        "00000000",
        "04444440",
        "04222240",
        "04211240",
        "04444440",
        "00030000",
        "00030000",
        "00343000",
    ],
    "roof_tl": [
        "00000444",
        "00044333",
        "00433332",
        "44332323",
        "43333333",
        "43232323",
        "43333333",
        "44444444",
    ],
    "roof_t": [
        "44444444",
        "33333333",
        "32323232",
        "33333333",
        "33232323",
        "33333333",
        "32323232",
        "44444444",
    ],
    "roof_tr": [
        "44400000",
        "33344000",
        "23333400",
        "32323344",
        "33333334",
        "32323234",
        "33333334",
        "44444444",
    ],
    "wall": [
        "44444444",
        "41111114",
        "41212114",
        "41111114",
        "44444444",
        "41121114",
        "41111114",
        "44444444",
    ],
    "window": [
        "44444444",
        "41111114",
        "41444414",
        "41422414",
        "41433414",
        "41444414",
        "41111114",
        "44444444",
    ],
    "door": [
        "44444444",
        "41111114",
        "41333314",
        "41322314",
        "41322314",
        "41324314",
        "41333314",
        "44444444",
    ],
    "floor": [
        "11111111",
        "11101111",
        "11211111",
        "11111101",
        "11112111",
        "10111111",
        "11111121",
        "11111111",
    ],
    "wall_in": [
        "44444444",
        "41212124",
        "42121214",
        "44444444",
        "41212124",
        "42121214",
        "44444444",
        "12121214",
    ],
    "rug": [
        "44444444",
        "42222224",
        "42133124",
        "42311324",
        "42311324",
        "42133124",
        "42222224",
        "44444444",
    ],
    "bed_top": [
        "04444440",
        "44111144",
        "41222214",
        "41222214",
        "41111114",
        "40000004",
        "40222204",
        "40222204",
    ],
    "bed_bot": [
        "40222204",
        "40222204",
        "40222204",
        "40222204",
        "40222204",
        "40222204",
        "40000004",
        "44444444",
    ],
    "table": [
        "00000000",
        "04444440",
        "04333340",
        "04322340",
        "04333340",
        "04444440",
        "00400400",
        "00400400",
    ],
    "chair": [
        "00000000",
        "00444400",
        "00433400",
        "00422400",
        "00444400",
        "00044000",
        "00044000",
        "00444400",
    ],
    "shelf": [
        "44444444",
        "40303034",
        "44444444",
        "40202024",
        "44444444",
        "40303034",
        "44444444",
        "44444444",
    ],
    "tv": [
        "44444444",
        "43333334",
        "43111134",
        "43122134",
        "43122134",
        "43111134",
        "43333334",
        "44444444",
    ],
    "stairs": [
        "44444444",
        "30000000",
        "44333333",
        "30000000",
        "44333333",
        "30000000",
        "44333333",
        "00000000",
    ],
    "cave": [
        "33333333",
        "34433443",
        "34322343",
        "43211234",
        "43211234",
        "34322343",
        "34433443",
        "33333333",
    ],
}

CURATED_RUNTIME_TILES.update(GENERATED_STYLE_TILE_OVERRIDES)


def color_dist(a, b):
    return sum((a[i] - b[i]) ** 2 for i in range(3))


def crop_grid_cell(sheet: Image.Image, col: int, row: int) -> Image.Image:
    w, h = sheet.size
    col_w = w / 2
    row_h = h / 6
    # Leave the dark separator lines out of the subject crop.
    margin_x = int(col_w * 0.045)
    margin_y = int(row_h * 0.06)
    x0 = int(col * col_w + margin_x)
    y0 = int(row * row_h + margin_y)
    x1 = int((col + 1) * col_w - margin_x)
    y1 = int((row + 1) * row_h - margin_y)
    return sheet.crop((x0, y0, x1, y1)).convert("RGB")


def crop_human_cell(sheet: Image.Image, pose: str, row: int) -> Image.Image:
    # The generated character reference has five useful columns and a blank
    # art-direction area on the right.
    active_w = int(sheet.size[0] * 0.74)
    col_w = active_w / 5
    row_h = sheet.size[1] / 8
    col = POSE_COLS[pose]
    margin_x = int(col_w * 0.08)
    margin_y = int(row_h * 0.14)
    x0 = int(col * col_w + margin_x)
    y0 = int(row * row_h + margin_y)
    x1 = int((col + 1) * col_w - margin_x)
    y1 = int((row + 1) * row_h - margin_y)
    return sheet.crop((x0, y0, x1, y1)).convert("RGB")


def crop_tile_cell(sheet: Image.Image, col: int, row: int) -> Image.Image:
    # The first part of the generated tiles/UI reference is a 10-column tile
    # grid. We intentionally crop from the inner cell so the white separators
    # never reach runtime.
    cell = sheet.size[0] / 10
    margin = int(cell * 0.08)
    x0 = int(col * cell + margin)
    y0 = int(row * cell + margin)
    x1 = int((col + 1) * cell - margin)
    y1 = int((row + 1) * cell - margin)
    return sheet.crop((x0, y0, x1, y1)).convert("RGB")


def crop_trainer_cell(sheet: Image.Image, col: int, row: int) -> Image.Image:
    col_w = sheet.size[0] / 2
    row_h = sheet.size[1] / len(TRAINERS)
    margin_x = int(col_w * 0.035)
    margin_y = int(row_h * 0.035)
    x0 = int(col * col_w + margin_x)
    y0 = int(row * row_h + margin_y)
    x1 = int((col + 1) * col_w - margin_x)
    y1 = int((row + 1) * row_h - margin_y)
    return sheet.crop((x0, y0, x1, y1)).convert("RGB")


def border_bg_color(im: Image.Image) -> tuple[int, int, int]:
    px = im.load()
    w, h = im.size
    samples = []
    for x in range(w):
        samples.append(px[x, 0])
        samples.append(px[x, h - 1])
    for y in range(h):
        samples.append(px[0, y])
        samples.append(px[w - 1, y])
    # Generated sheets often keep a dark grid line at the crop border. The real
    # cell background is the lightest repeated border color, so ignore the dark
    # lower-luminance samples when estimating the key color.
    samples.sort(key=lambda c: c[0] + c[1] + c[2])
    samples = samples[len(samples) // 2:]
    return tuple(sum(c[i] for c in samples) // len(samples) for i in range(3))


def subject_mask_and_bbox(
    im: Image.Image,
    pad_ratio: float = 0.025,
    min_pad: int = 4,
    drop_edge_artifacts: bool = True,
) -> tuple[Image.Image, tuple[int, int, int, int]]:
    bg = border_bg_color(im)
    px = im.load()
    w, h = im.size

    # Flood-fill the connected background. Generated sheets may have soft green
    # variation, so the threshold is intentionally generous.
    seen = [[False] * w for _ in range(h)]
    q = deque()
    # Some imagegen sheets keep dark separator rules on the crop edge. Seed the
    # flood fill from an inner band so those rules cannot trap the background.
    seed_band = max(3, int(min(w, h) * 0.055))
    for y in range(seed_band):
        for x in range(w):
            q.append((x, y))
            q.append((x, h - 1 - y))
    for x in range(seed_band):
        for y in range(h):
            q.append((x, y))
            q.append((w - 1 - x, y))

    while q:
        x, y = q.popleft()
        if not (0 <= x < w and 0 <= y < h) or seen[y][x]:
            continue
        if color_dist(px[x, y], bg) > 6500:
            continue
        seen[y][x] = True
        q.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))

    raw = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if not seen[y][x]:
                raw[y][x] = True

    # Remove leftover crop/grid rules from the generated reference sheet.
    keep = [[False] * w for _ in range(h)]
    visited = [[False] * w for _ in range(h)]
    for sy in range(h):
        for sx in range(w):
            if not raw[sy][sx] or visited[sy][sx]:
                continue
            q = deque([(sx, sy)])
            visited[sy][sx] = True
            pixels = []
            while q:
                x, y = q.popleft()
                pixels.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and raw[ny][nx] and not visited[ny][nx]:
                        visited[ny][nx] = True
                        q.append((nx, ny))
            xs_c = [p[0] for p in pixels]
            ys_c = [p[1] for p in pixels]
            cw = max(xs_c) - min(xs_c) + 1
            ch = max(ys_c) - min(ys_c) + 1
            touches_edge = min(xs_c) == 0 or min(ys_c) == 0 or max(xs_c) == w - 1 or max(ys_c) == h - 1
            density = len(pixels) / max(1, cw * ch)
            edge_rule_band = max(12, int(min(w, h) * 0.055))
            if touches_edge and (
                (ch <= edge_rule_band and cw > w * 0.35) or
                (cw <= edge_rule_band and ch > h * 0.35)
            ):
                continue
            if drop_edge_artifacts and touches_edge and (density < 0.18 or len(pixels) < w * h * 0.018):
                continue
            if ch <= 4 and cw > 18:
                continue
            if cw <= 4 and ch > 18:
                continue
            if len(pixels) < 10:
                continue
            for x, y in pixels:
                keep[y][x] = True

    mask = Image.new("L", (w, h), 0)
    mp = mask.load()
    xs, ys = [], []
    for y in range(h):
        for x in range(w):
            if keep[y][x]:
                mp[x, y] = 255
                xs.append(x)
                ys.append(y)
    if not xs:
        return mask, (0, 0, w, h)
    pad = max(min_pad, int(min(w, h) * pad_ratio))
    return mask, (
        max(0, min(xs) - pad),
        max(0, min(ys) - pad),
        min(w, max(xs) + pad + 1),
        min(h, max(ys) + pad + 1),
    )


def make_sprite(
    cell: Image.Image,
    size: int,
    *,
    fill: float = 0.88,
    y_bias: float = 0.56,
    pad_ratio: float = 0.025,
    min_pad: int = 4,
    mask_threshold: int = 50,
    outline: bool = True,
    drop_edge_artifacts: bool = True,
) -> list[str]:
    mask, (x0, y0, x1, y1) = subject_mask_and_bbox(
        cell,
        pad_ratio=pad_ratio,
        min_pad=min_pad,
        drop_edge_artifacts=drop_edge_artifacts,
    )
    subject = cell.crop((x0, y0, x1, y1))
    subject_mask = mask.crop((x0, y0, x1, y1))
    target = max(1, int(size * fill))
    scale = min(target / max(1, subject.width), target / max(1, subject.height))
    out_w = max(1, min(size, int(round(subject.width * scale))))
    out_h = max(1, min(size, int(round(subject.height * scale))))
    resized = subject.resize((out_w, out_h), Image.Resampling.LANCZOS)
    resized_mask = subject_mask.resize((out_w, out_h), Image.Resampling.LANCZOS)
    small = Image.new("RGB", (size, size), border_bg_color(cell))
    small_mask = Image.new("L", (size, size), 0)
    paste_xy = ((size - out_w) // 2, int((size - out_h) * y_bias))
    small.paste(resized, paste_xy)
    small_mask.paste(resized_mask, paste_xy)

    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            rgb = small.getpixel((x, y))
            if small_mask.getpixel((x, y)) < mask_threshold:
                row.append("0")
                continue
            idx = min(range(len(PAL)), key=lambda i: color_dist(rgb, PAL[i]))
            # Runtime sprites reserve 0 for transparency, so subject pixels use
            # visible inks.
            row.append(str(max(1, idx)))
        rows.append("".join(row))
    # A few generated sheets leave grid/baseline rules inside the crop. They
    # read as impossible full-width strokes in a tiny sprite, so strip them.
    mutable = [list(r) for r in rows]
    edge_band = max(4, size // 8)
    for y, row in enumerate(mutable):
        if (y < edge_band or y >= size - edge_band) and sum(c != "0" for c in row) > size * 0.72:
            mutable[y] = ["0"] * size
    for x in range(size):
        if (x < edge_band or x >= size - edge_band) and sum(mutable[y][x] != "0" for y in range(size)) > size * 0.72:
            for y in range(size):
                mutable[y][x] = "0"
    visited = [[False] * size for _ in range(size)]
    for sy in range(size):
        for sx in range(size):
            if mutable[sy][sx] == "0" or visited[sy][sx]:
                continue
            q = deque([(sx, sy)])
            visited[sy][sx] = True
            pixels = []
            while q:
                x, y = q.popleft()
                pixels.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if (
                        0 <= nx < size and 0 <= ny < size and
                        mutable[ny][nx] != "0" and not visited[ny][nx]
                    ):
                        visited[ny][nx] = True
                        q.append((nx, ny))
            xs = [p[0] for p in pixels]
            ys = [p[1] for p in pixels]
            cw = max(xs) - min(xs) + 1
            ch = max(ys) - min(ys) + 1
            touches_edge = min(xs) == 0 or min(ys) == 0 or max(xs) == size - 1 or max(ys) == size - 1
            if (ch <= 2 and cw > 10) or (cw <= 2 and ch > 10) or (touches_edge and len(pixels) < size * 4):
                for x, y in pixels:
                    mutable[y][x] = "0"
    if outline:
        outlined = [row[:] for row in mutable]
        for y, row in enumerate(mutable):
            for x, c in enumerate(row):
                if c == "0":
                    continue
                neighbors = (
                    (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1),
                    (x + 1, y + 1), (x - 1, y + 1), (x + 1, y - 1), (x - 1, y - 1),
                )
                touches_air = any(
                    nx < 0 or ny < 0 or nx >= size or ny >= size or mutable[ny][nx] == "0"
                    for nx, ny in neighbors
                )
                if touches_air and int(c) < 4:
                    outlined[y][x] = "4"
        mutable = outlined
    rule_run = max(16, int(size * 0.42))
    for y, row in enumerate(mutable):
        x = 0
        while x < size:
            if row[x] == "0":
                x += 1
                continue
            ink = row[x]
            start = x
            while x < size and row[x] == ink:
                x += 1
            end = x
            nonzero = sum(c != "0" for c in row)
            if end - start >= rule_run and nonzero <= (end - start) + 4:
                for xx in range(start, end):
                    mutable[y][xx] = "0"
    rows = ["".join(r) for r in mutable]
    return rows


def make_human_sprite(cell: Image.Image, size: int = 16) -> list[str]:
    """Pixel-convert a generated overworld pose into a crisp 16x16 sprite."""
    bg = border_bg_color(cell)
    px = cell.load()
    w, h = cell.size
    subject_threshold = 2400
    raw = [[color_dist(px[x, y], bg) > subject_threshold for x in range(w)] for y in range(h)]
    visited = [[False] * w for _ in range(h)]
    components = []
    for sy in range(h):
        for sx in range(w):
            if not raw[sy][sx] or visited[sy][sx]:
                continue
            q = deque([(sx, sy)])
            visited[sy][sx] = True
            pixels = []
            while q:
                x, y = q.popleft()
                pixels.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < w and 0 <= ny < h and raw[ny][nx] and not visited[ny][nx]:
                        visited[ny][nx] = True
                        q.append((nx, ny))
            components.append(pixels)
    if components:
        subject = max(components, key=len)
        xs = [x for x, _ in subject]
        ys = [y for _, y in subject]
        pad = max(6, min(w, h) // 22)
        cell = cell.crop((
            max(0, min(xs) - pad),
            max(0, min(ys) - pad),
            min(w, max(xs) + pad + 1),
            min(h, max(ys) + pad + 1),
        ))
        bg = border_bg_color(cell)
    side = max(cell.size)
    square = Image.new("RGB", (side, side), bg)
    paste_xy = ((side - cell.width) // 2, (side - cell.height) // 2)
    square.paste(cell, paste_xy)
    draw_size = max(1, size - 2)
    subject = square.resize((draw_size, draw_size), Image.Resampling.NEAREST)
    small = Image.new("RGB", (size, size), bg)
    small.paste(subject, ((size - draw_size) // 2, (size - draw_size) // 2))

    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            rgb = small.getpixel((x, y))
            if color_dist(rgb, bg) < subject_threshold:
                row.append("0")
                continue
            idx = min(range(len(PAL)), key=lambda i: color_dist(rgb, PAL[i]))
            row.append(str(max(1, idx)))
        rows.append("".join(row))

    mutable = [list(row) for row in rows]
    for y in range(min(3, size)):
        row = mutable[y]
        x = 0
        while x < size:
            if row[x] == "0":
                x += 1
                continue
            start = x
            while x < size and row[x] != "0":
                x += 1
            if x - start >= 5 and sum(c != "0" for c in row) <= (x - start) + 2:
                for xx in range(start, x):
                    row[xx] = "0"

    outlined = [row[:] for row in mutable]
    for y, row in enumerate(mutable):
        for x, c in enumerate(row):
            if c == "0":
                continue
            neighbors = ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
            touches_air = any(
                nx < 0 or ny < 0 or nx >= size or ny >= size or mutable[ny][nx] == "0"
                for nx, ny in neighbors
            )
            if touches_air:
                outlined[y][x] = "4"
                for nx, ny in neighbors:
                    if 0 < nx < size - 1 and 0 < ny < size - 1 and mutable[ny][nx] == "0":
                        outlined[ny][nx] = "4"
    mutable = outlined

    visited = [[False] * size for _ in range(size)]
    for sy in range(size):
        for sx in range(size):
            if mutable[sy][sx] == "0" or visited[sy][sx]:
                continue
            q = deque([(sx, sy)])
            visited[sy][sx] = True
            pixels = []
            while q:
                x, y = q.popleft()
                pixels.append((x, y))
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if (
                        0 <= nx < size and 0 <= ny < size and
                        mutable[ny][nx] != "0" and not visited[ny][nx]
                    ):
                        visited[ny][nx] = True
                        q.append((nx, ny))
            if len(pixels) < 3:
                for x, y in pixels:
                    mutable[y][x] = "0"
    return ["".join(row) for row in mutable]


def quantize_tile(cell: Image.Image) -> list[str]:
    # Tiles keep their whole cell instead of background-cutout extraction.
    small = cell.resize((8, 8), Image.Resampling.LANCZOS)
    rows = []
    for y in range(8):
        row = []
        for x in range(8):
            rgb = small.getpixel((x, y))
            idx = min(range(len(PAL)), key=lambda i: color_dist(rgb, PAL[i]))
            row.append(str(idx))
        rows.append("".join(row))
    return rows


def quantize_title_screen(sheet: Image.Image) -> list[str]:
    """Convert the generated title concept to the exact 160x144 runtime screen."""
    target_ratio = 160 / 144
    w, h = sheet.size
    current_ratio = w / h
    if current_ratio > target_ratio:
        crop_w = int(h * target_ratio)
        x0 = (w - crop_w) // 2
        sheet = sheet.crop((x0, 0, x0 + crop_w, h))
    elif current_ratio < target_ratio:
        crop_h = int(w / target_ratio)
        y0 = (h - crop_h) // 2
        sheet = sheet.crop((0, y0, w, y0 + crop_h))

    small = sheet.resize((160, 144), Image.Resampling.LANCZOS)
    px = small.load()
    for y in range(144):
        for x in range(160):
            rgb = px[x, y]
            idx = min(range(len(PAL)), key=lambda i: color_dist(rgb, PAL[i]))
            px[x, y] = PAL[idx]

    # The generated composition gives us the logo, protagonist, fámulo and
    # frame. Runtime owns the menu text so it can react to save availability.
    draw = ImageDraw.Draw(small)
    draw.rectangle([8, 110, 151, 138], fill=PAL[0])
    draw.line([12, 111, 147, 111], fill=PAL[2])

    rows = []
    for y in range(144):
        row = []
        for x in range(160):
            rgb = px[x, y]
            idx = min(range(len(PAL)), key=lambda i: color_dist(rgb, PAL[i]))
            row.append(str(idx))
        rows.append("".join(row))
    return rows


def screen_rows_to_image(rows: list[str]) -> Image.Image:
    im = Image.new("RGB", (160, 144), PAL[0])
    px = im.load()
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            px[x, y] = PAL[int(c)]
    return im


def preview_sprite(draw, rows, x0, y0, scale):
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            v = int(c)
            if v == 0:
                continue
            draw.rectangle(
                [x0 + x * scale, y0 + y * scale, x0 + (x + 1) * scale - 1, y0 + (y + 1) * scale - 1],
                fill=PAL[v],
            )


def main():
    sheet = Image.open(CREATURE_SRC).convert("RGB")
    data = {"palette": PAL, "creatures": {}, "humans": {}, "tiles": {}}
    for i, species in enumerate(SPECIES):
        front_cell = crop_grid_cell(sheet, 0, i)
        back_cell = crop_grid_cell(sheet, 1, i)
        data["creatures"][species] = {
            "front": make_sprite(front_cell, 56, fill=0.93, y_bias=0.62, pad_ratio=0.016, min_pad=3),
            "back": make_sprite(back_cell, 48, fill=0.94, y_bias=0.64, pad_ratio=0.012, min_pad=2),
        }

    human_sheet = Image.open(HUMAN_SRC).convert("RGB")
    for row, human in enumerate(HUMANS):
        data["humans"][human] = {
            pose: make_human_sprite(crop_human_cell(human_sheet, pose, row))
            for pose in POSE_COLS
        }

    tile_sheet = Image.open(TILE_SRC).convert("RGB")
    for name, (col, row) in TILE_CELLS.items():
        data["tiles"][name] = quantize_tile(crop_tile_cell(tile_sheet, col, row))
    # Door halves are runtime conveniences used by older map code.
    data["tiles"]["wall_door_l"] = data["tiles"]["wall"]
    data["tiles"]["wall_door_r"] = data["tiles"]["wall"]
    # The imagegen sheet sets direction and motif; these hand-snapped runtime
    # tiles preserve that direction at true 8x8 scale without muddy downsampling.
    for name, rows in CURATED_RUNTIME_TILES.items():
        data["tiles"][name] = rows

    if TITLE_SRC.exists():
        title_sheet = Image.open(TITLE_SRC).convert("RGB")
        data["title"] = {"screen": quantize_title_screen(title_sheet)}

    if TRAINER_SRC.exists():
        trainer_sheet = Image.open(TRAINER_SRC).convert("RGB")
        data["trainers"] = {}
        for row, trainer in enumerate(TRAINERS):
            data["trainers"][trainer] = {
                "front": make_sprite(
                    crop_trainer_cell(trainer_sheet, 0, row),
                    56,
                    fill=0.95,
                    y_bias=0.62,
                    pad_ratio=0.016,
                    min_pad=3,
                ),
                "back": make_sprite(
                    crop_trainer_cell(trainer_sheet, 1, row),
                    56,
                    fill=0.95,
                    y_bias=0.62,
                    pad_ratio=0.016,
                    min_pad=3,
                ),
            }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(data, indent=2), encoding="utf-8")

    cell_w, cell_h, scale = 156, 132, 2
    preview = Image.new("RGB", (cell_w * 2, cell_h * len(SPECIES)), PAL[0])
    draw = ImageDraw.Draw(preview)
    for i, species in enumerate(SPECIES):
        y = i * cell_h
        draw.rectangle([0, y, cell_w * 2 - 1, y + cell_h - 1], outline=PAL[3])
        preview_sprite(draw, data["creatures"][species]["front"], 18, y + 10, scale)
        preview_sprite(draw, data["creatures"][species]["back"], cell_w + 30, y + 18, scale)
    OUT_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    preview.save(OUT_PREVIEW)

    human_cell_w, human_cell_h, human_scale = 48, 42, 2
    human_preview = Image.new("RGB", (human_cell_w * 4, human_cell_h * len(HUMANS)), PAL[0])
    draw = ImageDraw.Draw(human_preview)
    for row, human in enumerate(HUMANS):
        y = row * human_cell_h
        for col, pose in enumerate(("down", "up", "left", "right")):
            x = col * human_cell_w
            draw.rectangle([x, y, x + human_cell_w - 1, y + human_cell_h - 1], outline=PAL[4])
            preview_sprite(draw, data["humans"][human][pose], x + 8, y + 4, human_scale)
    human_preview.save(OUT_HUMAN_PREVIEW)

    tile_names = list(CURATED_RUNTIME_TILES)
    tile_scale = 6
    tile_cols = 8
    tile_cell = 54
    tile_rows = (len(tile_names) + tile_cols - 1) // tile_cols
    tile_preview = Image.new("RGB", (tile_cols * tile_cell, tile_rows * tile_cell), PAL[0])
    draw = ImageDraw.Draw(tile_preview)
    for i, name in enumerate(tile_names):
        col = i % tile_cols
        row = i // tile_cols
        x0 = col * tile_cell
        y0 = row * tile_cell
        draw.rectangle([x0, y0, x0 + tile_cell - 1, y0 + tile_cell - 1], outline=PAL[4])
        tile = data["tiles"][name]
        for ty, tile_row in enumerate(tile):
            for tx, c in enumerate(tile_row):
                v = int(c)
                draw.rectangle(
                    [x0 + 3 + tx * tile_scale, y0 + 3 + ty * tile_scale,
                     x0 + 3 + (tx + 1) * tile_scale - 1, y0 + 3 + (ty + 1) * tile_scale - 1],
                    fill=PAL[v],
                )
    tile_preview.save(OUT_TILE_PREVIEW)
    if "title" in data:
        screen_rows_to_image(data["title"]["screen"]).save(OUT_TITLE_PREVIEW)
    if "trainers" in data:
        trainer_cell_w, trainer_cell_h, trainer_scale = 84, 78, 1
        trainer_preview = Image.new(
            "RGB",
            (trainer_cell_w * 2, trainer_cell_h * len(TRAINERS)),
            PAL[0],
        )
        draw = ImageDraw.Draw(trainer_preview)
        for row, trainer in enumerate(TRAINERS):
            y = row * trainer_cell_h
            for col, pose in enumerate(("front", "back")):
                x = col * trainer_cell_w
                draw.rectangle(
                    [x, y, x + trainer_cell_w - 1, y + trainer_cell_h - 1],
                    outline=PAL[4],
                )
                preview_sprite(
                    draw,
                    data["trainers"][trainer][pose],
                    x + 14,
                    y + 11,
                    trainer_scale,
                )
        trainer_preview.save(OUT_TRAINER_PREVIEW)
    print(OUT_JSON)
    print(OUT_PREVIEW)
    print(OUT_HUMAN_PREVIEW)
    print(OUT_TILE_PREVIEW)
    if "title" in data:
        print(OUT_TITLE_PREVIEW)
    if "trainers" in data:
        print(OUT_TRAINER_PREVIEW)


if __name__ == "__main__":
    main()
