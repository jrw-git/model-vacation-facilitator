#!/usr/bin/env python3
"""make_wordsearch.py — grow a one-of-a-kind winter word search.

Every seed deals a fresh puzzle: ten winter words hidden in a 15x15 grid of
drift-frosted letters (eight directions, crossings allowed), on a snowy
chart with little quilled corner snowflakes. Renders:

  * a print-ready SVG chart,
  * a high-resolution PNG of the same chart,
  * an answer-key SVG with the hidden trails highlighted.

Usage:
    python make_wordsearch.py --seed 1224     # the Christmas-eve puzzle
    python make_wordsearch.py                 # a random puzzle
    python make_wordsearch.py --smoke         # self-test, writes nothing

Pillow only. The same seed always regrows the same puzzle and answers.
"""
import argparse
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------ word pool ---
# All A–Z, longest 12 letters, all cozy-winter. Seeded pick of 10 per puzzle.
WORDS = [
    "FROST", "SNOWFLAKE", "BLIZZARD", "MITTENS", "CABIN", "EMBER",
    "SCARF", "HEARTH", "SLEDDING", "CAROL", "WREATH", "HOLLY",
    "ORIOLE", "COCOA", "MARSHMALLOW", "STOCKING", "CHIMNEY", "SLED",
    "SKATE", "IGLOO", "PARKA", "SNOWMAN", "DRIFT", "FLURRY",
    "TWILIGHT", "LANTERN", "BELLS", "SILVER", "COZY", "QUILT",
    "WOOL", "STARLIGHT", "DEER", "GUST", "BUNDLE", "BOOTS",
    "MULLED", "CIDER", "GINGERBREAD", "PINE", "SNOWFALL", "FIRELIGHT",
]

N = 15          # grid side
NUM_WORDS = 10

# Eight directions: E, SE, S, SW, W, NW, N, NE (no backwards words).
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]

# ------------------------------------------------------------ palette ---
PAPER = (246, 249, 253)
INK = (38, 51, 74)
INK_SOFT = (96, 112, 140)
GRID_LINE = (198, 214, 232)
GRID_FRAME = (120, 146, 178)
SNOWFLAKE_INK = (172, 196, 222)
TRAIL = (250, 214, 130)          # answer-key highlight
TRAIL_EDGE = (222, 168, 66)

FONT_DIR = Path("C:/Windows/Fonts")


def font(name, size):
    p = FONT_DIR / name
    if p.exists():
        return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


# ------------------------------------------------------------ puzzle ---
def build_puzzle(seed):
    """Return (grid, placements). grid: N×N list of str; placements:
    list of (word, [(r, c), ...]) in the order found."""
    rng = random.Random(seed)
    grid = [[None] * N for _ in range(N)]
    pool = rng.sample(WORDS, NUM_WORDS)
    # Deal longer words first — they have fewer places to fit.
    pool.sort(key=lambda w: -len(w))
    placements = []
    for word in pool:
        placed = False
        for _ in range(400):
            dx, dy = rng.choice(DIRS)
            r = rng.randrange(N)
            c = rng.randrange(N)
            end_r = r + dy * (len(word) - 1)
            end_c = c + dx * (len(word) - 1)
            if not (0 <= end_r < N and 0 <= end_c < N):
                continue
            cells = [(r + dy * i, c + dx * i) for i in range(len(word))]
            ok = all(grid[rr][cc] in (None, ch) for (rr, cc), ch in zip(cells, word))
            if not ok:
                continue
            for (rr, cc), ch in zip(cells, word):
                grid[rr][cc] = ch
            placements.append((word, cells))
            placed = True
            break
        if not placed:
            raise RuntimeError(f"could not place {word!r} (seed {seed})")
    # Drift-fill: common letters, softly weighted.
    bag = "EEEEAAAIIIOOONNRSTTLDDGUBCMYPFHKWVXJQZ"
    for r in range(N):
        for c in range(N):
            if grid[r][c] is None:
                grid[r][c] = rng.choice(bag)
    return grid, placements


# ------------------------------------------------------------ layout ---
# Shared unit-space layout so PNG and SVG come out identical.
CELL = 44
GRID_W = CELL * N                      # 660
W, H = 820, 1120
GX = (W - GRID_W) / 2                  # 80
GY = 150
WORD_COLS_X = [GX, GX + 360]
WORD_ROW_Y0 = 906
WORD_ROW_DY = 38


def snowflake_lines(cx, cy, radius):
    """Six arms with a pair of branch ticks each — [(x1,y1,x2,y2), ...]."""
    segs = []
    for k in range(6):
        a = math.radians(60 * k - 90)
        ux, uy = math.cos(a), math.sin(a)
        ex, ey = cx + ux * radius, cy + uy * radius
        segs.append((cx, cy, ex, ey))
        for t in (0.55, 0.78):
            bx, by = cx + ux * radius * t, cy + uy * radius * t
            bl = radius * (0.30 if t == 0.55 else 0.22)
            for s in (0.55, -0.55):
                b = a + s
                segs.append((bx, by, bx + math.cos(b) * bl, by + math.sin(b) * bl))
    return segs


FLAKE_CORNERS = [(40, 118, 24), (780, 118, 24)]

FOOTER = "grown on Christmas eve · make_wordsearch.py"


# ------------------------------------------------------------ PNG ---
def render_png(seed, grid, placements, path, answers=False):
    S = 2  # supersample
    img = Image.new("RGB", (W * S, H * S), PAPER)
    d = ImageDraw.Draw(img, "RGBA")

    # corner snowflakes
    for cx, cy, r in FLAKE_CORNERS:
        for x1, y1, x2, y2 in snowflake_lines(cx, cy, r):
            d.line([x1 * S, y1 * S, x2 * S, y2 * S], fill=SNOWFLAKE_INK, width=S)

    # title + subtitle
    f_title = font("georgiab.ttf", 40 * S)
    f_sub = font("georgiai.ttf", 16 * S)
    t = "A Winter Word Search"
    tw = d.textlength(t, font=f_title)
    d.text(((W * S - tw) / 2, 52 * S), t, font=f_title, fill=INK)
    sub = "ten words are hidden in the drift — in any of eight directions"
    sw = d.textlength(sub, font=f_sub)
    d.text(((W * S - sw) / 2, 112 * S), sub, font=f_sub, fill=INK_SOFT)

    # answer trails first (under the grid lines)
    if answers:
        for word, cells in placements:
            rs = [r for r, _ in cells]
            cs = [c for _, c in cells]
            x0, y0 = GX + min(cs) * CELL + 3, GY + min(rs) * CELL + 3
            x1 = GX + (max(cs) + 1) * CELL - 3
            y1 = GY + (max(rs) + 1) * CELL - 3
            d.rounded_rectangle(
                [x0 * S, y0 * S, x1 * S, y1 * S],
                radius=8 * S, fill=TRAIL + (110,), outline=TRAIL_EDGE + (200,), width=S)

    # grid
    for i in range(N + 1):
        d.line([(GX * S, (GY + i * CELL) * S), ((GX + GRID_W) * S, (GY + i * CELL) * S)],
               fill=GRID_LINE, width=max(1, S // 2))
        d.line([((GX + i * CELL) * S, GY * S), ((GX + i * CELL) * S, (GY + GRID_W) * S)],
               fill=GRID_LINE, width=max(1, S // 2))
    d.rectangle([GX * S, GY * S, (GX + GRID_W) * S, (GY + GRID_W) * S],
                outline=GRID_FRAME, width=2 * S)

    f_letter = font("georgia.ttf", 25 * S)
    for r in range(N):
        for c in range(N):
            x = (GX + c * CELL + CELL / 2) * S
            y = (GY + r * CELL + CELL / 2 + 1) * S
            d.text((x, y), grid[r][c], font=f_letter, fill=INK, anchor="mm")

    # word list
    f_head = font("georgiab.ttf", 19 * S)
    d.text((GX * S, 866 * S), "FIND THESE TEN", font=f_head, fill=INK)
    d.line([(GX * S, 892 * S), ((GX + GRID_W) * S, 892 * S)], fill=GRID_FRAME, width=S)
    f_word = font("georgia.ttf", 19 * S)
    words_sorted = sorted(w for w, _ in placements)
    for i, w in enumerate(words_sorted):
        col, row = divmod(i, NUM_WORDS // 2)
        x = WORD_COLS_X[col] * S
        y = (WORD_ROW_Y0 + row * WORD_ROW_DY) * S
        d.rectangle([x, y - 2 * S, x + 13 * S, y + 11 * S], outline=INK_SOFT, width=S)
        d.text((x + 22 * S, y - 4 * S), w, font=f_word, fill=INK)

    # footer
    f_foot = font("georgiai.ttf", 13 * S)
    foot = f"{FOOTER} · seed {seed}" + ("  ·  ANSWER KEY" if answers else "")
    fw = d.textlength(foot, font=f_foot)
    d.text(((W * S - fw) / 2, 1080 * S), foot, font=f_foot, fill=INK_SOFT)

    img = img.resize((W * S, H * S), Image.LANCZOS)
    img.save(path)


# ------------------------------------------------------------ SVG ---
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render_svg(seed, grid, placements, path, answers=False):
    SERIF = "Georgia, 'Times New Roman', serif"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'width="{W}" height="{H}" font-family="{SERIF}">',
        f'<rect width="{W}" height="{H}" fill="rgb{PAPER}"/>',
    ]
    for cx, cy, r in FLAKE_CORNERS:
        for x1, y1, x2, y2 in snowflake_lines(cx, cy, r):
            parts.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="rgb{SNOWFLAKE_INK}" stroke-width="1.2"/>')
    parts.append(
        f'<text x="{W/2}" y="86" text-anchor="middle" font-size="40" '
        f'font-weight="bold" letter-spacing="2" fill="rgb{INK}">A Winter Word Search</text>')
    parts.append(
        f'<text x="{W/2}" y="124" text-anchor="middle" font-size="16" font-style="italic" '
        f'fill="rgb{INK_SOFT}">ten words are hidden in the drift — in any of eight directions</text>')

    if answers:
        for word, cells in placements:
            rs = [r for r, _ in cells]
            cs = [c for _, c in cells]
            x = GX + min(cs) * CELL + 3
            y = GY + min(rs) * CELL + 3
            w = (max(cs) - min(cs) + 1) * CELL - 6
            h = (max(rs) - min(rs) + 1) * CELL - 6
            parts.append(
                f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" '
                f'fill="rgb{TRAIL}" fill-opacity="0.45" '
                f'stroke="rgb{TRAIL_EDGE}" stroke-opacity="0.8"/>')

    gl = GRID_LINE and "rgb%s" % (GRID_LINE,)
    for i in range(1, N):
        parts.append(f'<line x1="{GX}" y1="{GY + i*CELL}" x2="{GX+GRID_W}" y2="{GY + i*CELL}" '
                     f'stroke="{gl}" stroke-width="0.6"/>')
        parts.append(f'<line x1="{GX + i*CELL}" y1="{GY}" x2="{GX + i*CELL}" y2="{GY+GRID_W}" '
                     f'stroke="{gl}" stroke-width="0.6"/>')
    parts.append(f'<rect x="{GX}" y="{GY}" width="{GRID_W}" height="{GRID_W}" fill="none" '
                 f'stroke="rgb{GRID_FRAME}" stroke-width="1.5"/>')

    for r in range(N):
        for c in range(N):
            x = GX + c * CELL + CELL / 2
            y = GY + r * CELL + CELL / 2 + 8
            parts.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" '
                         f'font-size="24" fill="rgb{INK}">{grid[r][c]}</text>')

    parts.append(f'<text x="{GX}" y="880" font-size="19" font-weight="bold" '
                 f'letter-spacing="1" fill="rgb{INK}">FIND THESE TEN</text>')
    parts.append(f'<line x1="{GX}" y1="892" x2="{GX+GRID_W}" y2="892" '
                 f'stroke="rgb{GRID_FRAME}" stroke-width="1"/>')
    for i, w in enumerate(sorted(w for w, _ in placements)):
        col, row = divmod(i, NUM_WORDS // 2)
        x, y = WORD_COLS_X[col], WORD_ROW_Y0 + row * WORD_ROW_DY
        parts.append(f'<rect x="{x}" y="{y-3}" width="13" height="13" fill="none" '
                     f'stroke="rgb{INK_SOFT}" stroke-width="1"/>')
        parts.append(f'<text x="{x+22}" y="{y+9}" font-size="19" '
                     f'fill="rgb{INK}">{w}</text>')

    foot = f"{FOOTER} · seed {seed}" + ("  ·  ANSWER KEY" if answers else "")
    parts.append(f'<text x="{W/2}" y="1090" text-anchor="middle" font-size="13" '
                 f'font-style="italic" fill="rgb{INK_SOFT}">{esc(foot)}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


# ------------------------------------------------------------ smoke ---
def smoke():
    for seed in (1224, 1225, 7, 99999):
        grid, placements = build_puzzle(seed)
        assert len(placements) == NUM_WORDS
        assert len({w for w, _ in placements}) == NUM_WORDS
        for row in grid:
            assert len(row) == N and all(ch.isalpha() and ch.isupper() for ch in row)
        for word, cells in placements:
            seen = "".join(grid[r][c] for r, c in cells)
            assert seen == word, (seed, word, seen)
            # a straight line in one of the eight directions
            rs = {cells[i+1][0] - cells[i][0] for i in range(len(cells) - 1)}
            cs = {cells[i+1][1] - cells[i][1] for i in range(len(cells) - 1)}
            assert len(rs) == 1 or len(cs) == 1
    # regrow determinism
    a = build_puzzle(1224)
    b = build_puzzle(1224)
    assert a[0] == b[0] and a[1] == b[1]
    print("smoke ok")


# ------------------------------------------------------------ main ---
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    if args.smoke:
        smoke()
        return
    seed = args.seed if args.seed is not None else random.randrange(1_000_000)
    grid, placements = build_puzzle(seed)
    stem = HERE / f"wordsearch_winter_{seed:05d}"
    render_png(seed, grid, placements, stem.with_suffix(".png"))
    render_svg(seed, grid, placements, Path(str(stem) + ".svg"))
    render_svg(seed, grid, placements, Path(str(stem) + "_answers.svg"), answers=True)
    print(f"grew word search seed {seed}:")
    print("  " + ", ".join(w for w, _ in placements))
    print(f"  -> {stem.name}.png / .svg / _answers.svg")


if __name__ == "__main__":
    main()