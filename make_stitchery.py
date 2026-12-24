#!/usr/bin/env python3
"""make_stitchery.py — grow a one-of-a-kind snowflake cross-stitch pattern.

Every seed grows a unique six-fold snowflake motif on a stitch grid,
assigns it a cozy floss palette, and renders:

  * a proper pattern chart (symbol grid, floss legend, stitch count),
  * a stitched preview (X-stitches on ecru aida cloth),
  * a print-friendly SVG chart.

Usage:
    python make_stitchery.py --seed 1224        # the showcase flake
    python make_stitchery.py                    # a random pattern
    python make_stitchery.py --smoke            # self-test, writes nothing
"""
import argparse
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent

# ---------------------------------------------------------------- palette ---
# Fictional-but-plausible DMC-style floss names. Each motif layer gets one
# floss; the same seed always regrows the same pattern and palette.
PALETTE = {
    "A": ("Midnight Fjord", (23, 42, 79)),      # main arms
    "B": ("Glacier Blue", (58, 110, 165)),      # side branches
    "C": ("Frost Sheen", (150, 188, 214)),      # sub-branches, tips, sparkles
    "D": ("Ember Red", (178, 44, 40)),          # tiny warm heart at center
    "E": ("Star Gold", (214, 164, 60)),         # halo ring of stars
}

GRID = 49  # stitch grid: odd, keeps a true center stitch


# ------------------------------------------------------------ motif growth ---
def build_grid(seed):
    """Grow the motif and return {layer_letter: set((x,y))} on GRID×GRID."""
    rng = random.Random(seed)
    n = GRID
    c = (n - 1) / 2.0 + 0.5  # center of the middle stitch, not its corner

    # --- grow one up-pointing wedge (arm along -Y), then symmetrize ---
    L = rng.uniform(20.0, 22.0)
    nb = rng.randint(3, 5)
    wedge_B, wedge_C = [], []
    for i in range(nb):
        t = min(0.28 + 0.64 * (i + rng.uniform(0, 0.45)) / nb, 0.96)
        # branches taper toward the tip and never reach the neighbor arm,
        # so the flake keeps six distinct points instead of a solid disc
        blen = L * (1.05 - t) * rng.uniform(0.42, 0.6)
        bang = math.radians(rng.uniform(58, 72))
        rx, ry = c, c - t * L
        for sgn in (1, -1):
            ex = rx + sgn * math.sin(bang) * blen
            ey = ry - math.cos(bang) * blen
            wedge_B.append(((rx, ry), (ex, ey)))
            if rng.random() < 0.45:
                mx = rx + 0.66 * (ex - rx)
                my = ry + 0.66 * (ey - ry)
                wedge_C.append(((mx, my),
                                (mx + sgn * math.sin(bang * 0.55) * blen * 0.3,
                                 my - math.cos(bang * 0.55) * blen * 0.3)))
            if rng.random() < 0.22:
                d = 1.1
                tip = (ex, ey - d * 1.4)
                wedge_C.append(((ex - d, ey), tip))
                wedge_C.append(((ex + d, ey), tip))
                wedge_C.append(((ex - d, ey), (ex, ey + d)))
                wedge_C.append(((ex, ey + d), tip))

    def rot(p, k):
        a = math.radians(60 * k)
        x, y = p[0] - c, p[1] - c
        return (c + x * math.cos(a) - y * math.sin(a),
                c + x * math.sin(a) + y * math.cos(a))

    def mirror(p):
        return (2 * c - p[0], p[1])

    segs = {"A": [], "B": [], "C": []}
    for k in range(6):
        segs["A"].append((rot((c, c), k), rot((c, c - L), k)))
        for (p, q) in wedge_B:
            segs["B"].append((rot(p, k), rot(q, k)))
        for (p, q) in wedge_C:
            segs["C"].append((rot(p, k), rot(q, k)))
            segs["C"].append((rot(mirror(p), k), rot(mirror(q), k)))
    # mirror the main branches too, so the flake is fully 12-fold
    segs_B_all = []
    for k in range(6):
        for (p, q) in wedge_B:
            pm = (2 * c - p[0], p[1])
            qm = (2 * c - q[0], q[1])
            segs_B_all.append((rot(pm, k), rot(qm, k)))
    segs["B"] = segs_B_all

    # --- rasterize at 16x supersampling, sample cell centers ---
    S = 16
    W = n * S
    widths = {"A": 0.85, "B": 0.7, "C": 0.6}  # arm > branch > frost
    masks = {}
    for layer in ("A", "B", "C"):
        img = Image.new("L", (W, W), 0)
        d = ImageDraw.Draw(img)
        for (p, q) in segs[layer]:
            d.line([p[0] * S, p[1] * S, q[0] * S, q[1] * S],
                   fill=255, width=max(2, int(round(widths[layer] * S))))
        masks[layer] = img
    occ = {layer: set() for layer in ("A", "B", "C", "D", "E")}
    for layer, img in masks.items():
        px = img.load()
        for gy in range(n):
            for gx in range(n):
                # sample a small mirror-symmetric neighborhood (offsets that
                # map onto themselves under x -> n-1-x) so thin diagonals
                # survive without breaking the flake's symmetry
                hit = False
                for dx in (-2, -1, 0, 1):
                    for dy in (-2, -1, 0, 1):
                        if px[gx * S + S // 2 + dx, gy * S + S // 2 + dy] > 100:
                            hit = True
                    if hit:
                        break
                if hit:
                    occ[layer].add((gx, gy))

    # --- fixed furniture: arm tips, center heart, star halo ---
    for k in range(6):
        a = math.radians(-90 + 60 * k)
        tx, ty = c + math.cos(a) * (L + 1.3), c + math.sin(a) * (L + 1.3)
        gx, gy = int(math.floor(tx)), int(math.floor(ty))
        if 0 <= gx < n and 0 <= gy < n:
            occ["C"].add((gx, gy))
    # halo ring of gold stars between the arms
    halo_r = L * 0.52
    for k in range(6):
        a = math.radians(-60 + 60 * k)
        hx = int(math.floor(c + math.cos(a) * halo_r))
        hy = int(math.floor(c + math.sin(a) * halo_r))
        if 0 <= hx < n and 0 <= hy < n:
            occ["E"].add((hx, hy))

    # Enforce mirror symmetry on the stitched layers: the rasterizer's
    # edge rounding is direction-dependent, so a hand-full of fringe
    # stitches can fall one side of the axis only. Cross-stitch charts
    # are symmetric by decree -- union each layer with its mirror.
    for layer in ("A", "B", "C", "E"):
        occ[layer] |= {(n - 1 - x, y) for (x, y) in occ[layer]}

    # ember heart: center stitch plus four neighbors
    ci = n // 2
    occ["D"].add((ci, ci))
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if (ci + dx, ci + dy) not in occ["C"]:
            occ["D"].add((ci + dx, ci + dy))
    # a few drifting sparkles in the corners, mirrored for symmetry
    for _ in range(5):
        sx = rng.randint(1, 8)
        sy = rng.randint(1, n - 2)
        occ["C"].add((sx, sy))
        occ["C"].add((n - 1 - sx, sy))

    return occ


# --------------------------------------------------------------- rendering ---
def render_chart(seed, occ, cell=18):
    n = GRID
    margin = cell * 2
    legend_w = cell * 16
    W = margin * 2 + n * cell + legend_w
    H = margin * 2 + n * cell + cell * 4
    img = Image.new("RGB", (W, H), (250, 248, 242))
    d = ImageDraw.Draw(img)

    def font(sz, bold=False):
        path = "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"
        return ImageFont.truetype(path, sz)

    ox, oy = margin, margin
    # grid
    for i in range(n + 1):
        w = 2 if i % 10 == 0 else 1
        col = (160, 168, 178) if i % 10 == 0 else (222, 226, 232)
        d.line([(ox, oy + i * cell), (ox + n * cell, oy + i * cell)], fill=col, width=w)
        d.line([(ox + i * cell, oy), (ox + i * cell, oy + n * cell)], fill=col, width=w)
    # symbols
    f = font(int(cell * 0.62), bold=True)
    for layer in ("A", "B", "C", "D", "E"):
        sym = layer
        for (gx, gy) in occ.get(layer, ()):
            x0 = ox + gx * cell
            y0 = oy + gy * cell
            d.rectangle([x0 + 1, y0 + 1, x0 + cell - 1, y0 + cell - 1],
                        fill=(255, 255, 255))
            d.text((x0 + cell / 2, y0 + cell / 2 - 1), sym, font=f,
                   fill=(60, 60, 66), anchor="mm")
    # coordinates
    fn = font(max(10, int(cell * 0.55)))
    for i in range(0, n + 1, 10):
        d.text((ox + i * cell, oy - cell), str(i), font=fn,
               fill=(120, 126, 134), anchor="mm")
        d.text((ox - cell, oy + i * cell), str(i), font=fn,
               fill=(120, 126, 134), anchor="mm")
    # legend
    lx = ox + n * cell + cell * 1.5
    ly = oy
    d.text((lx, ly), "FLOSS", font=font(int(cell * 0.8), True), fill=(40, 44, 52))
    ly += cell * 1.6
    for layer in ("A", "B", "C", "D", "E"):
        name, rgb = PALETTE[layer]
        d.rectangle([lx, ly, lx + cell * 0.9, ly + cell * 0.9],
                    fill=rgb, outline=(90, 90, 96))
        d.text((lx + cell * 2.0, ly + cell * 0.45), f"{layer}  {name}",
               font=font(int(cell * 0.62), True), fill=(40, 44, 52), anchor="lm")
        ly += cell * 1.35
    ly += cell * 0.6
    d.text((lx, ly), f"seed {seed}", font=fn, fill=(120, 126, 134))
    ly += cell * 1.0
    d.text((lx, ly), f"{n} × {n} stitches", font=fn, fill=(120, 126, 134))
    ly += cell * 1.0
    d.text((lx, ly), "~8.9 cm on 14-count aida", font=fn, fill=(120, 126, 134))
    # title
    d.text((ox, oy + n * cell + cell * 1.4), f"WINTER SAMPLER · seed {seed}",
           font=font(int(cell * 0.95), True), fill=(30, 36, 46))
    d.text((ox, oy + n * cell + cell * 2.8),
           "cross-stitch pattern · snowflake series", font=fn,
           fill=(110, 116, 124))
    return img


def render_preview(seed, occ, cell=14):
    n = GRID
    pad = cell * 3
    W = H = pad * 2 + n * cell
    bg = (243, 236, 221)  # ecru aida
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    srng = random.Random(seed)

    # aida weave texture
    for i in range(0, n + 1):
        x = pad + i * cell
        d.line([(x, pad), (x, pad + n * cell)], fill=(232, 223, 204), width=1)
        d.line([(pad, pad + i * cell), (pad + n * cell, pad + i * cell)],
               fill=(232, 223, 204), width=1)

    def shade(rgb, f):
        return tuple(max(0, min(255, int(v * f))) for v in rgb)

    for gy in range(n):
        for gx in range(n):
            # thread color: strongest layer wins, D > C > B > A for overlaps
            layer = None
            for cand in ("D", "E", "C", "B", "A"):
                if (gx, gy) in occ.get(cand, ()):
                    layer = cand
                    break
            if layer is None:
                continue
            name, rgb = PALETTE[layer]
            f = srng.uniform(0.86, 1.06)  # per-stitch thread shade jitter
            col = shade(rgb, f)
            x0, y0 = pad + gx * cell, pad + gy * cell
            x1, y1 = x0 + cell, y0 + cell
            j = 0.16
            # two crossed stitches, slightly irregular for a hand-stitched look
            d.line([(x0 + cell * 0.12, y0 + cell * (0.12 + srng.uniform(-j, j) * 0.3)),
                    (x1 - cell * 0.12, y1 - cell * 0.14)],
                   fill=col, width=max(2, cell // 3))
            d.line([(x1 - cell * 0.12, y0 + cell * (0.14 + srng.uniform(-j, j) * 0.3)),
                    (x0 + cell * 0.12, y1 - cell * 0.12)],
                   fill=col, width=max(2, cell // 3))

    # soft vignette-free framing line
    d.rectangle([pad - cell, pad - cell, pad + n * cell + cell,
                 pad + n * cell + cell], outline=(205, 194, 170), width=2)
    return img


# -------------------------------------------------------------- SVG chart ---
def render_svg(seed, occ):
    n = GRID
    cell = 20
    m = 40
    legend_h = 150
    W = m * 2 + n * cell
    H = m * 2 + n * cell + legend_h
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
           f'viewBox="0 0 {W} {H}">']
    out.append(f'<rect width="{W}" height="{H}" fill="#faf8f2"/>')
    # cells
    order = ("A", "B", "C", "D", "E")
    for layer in order:
        name, rgb = PALETTE[layer]
        hx = "#{:02x}{:02x}{:02x}".format(*rgb)
        for (gx, gy) in sorted(occ.get(layer, ()), key=lambda p: (p[1], p[0])):
            out.append(f'<rect x="{m + gx*cell}" y="{m + gy*cell}" width="{cell}" '
                       f'height="{cell}" fill="{hx}"/>')
    # grid every 10
    for i in range(0, n + 1, 10):
        out.append(f'<line x1="{m + i*cell}" y1="{m}" x2="{m + i*cell}" y2="{m + n*cell}" stroke="#b9c0ca" stroke-width="1"/>')
        out.append(f'<line x1="{m}" y1="{m + i*cell}" x2="{m + n*cell}" y2="{m + i*cell}" stroke="#b9c0ca" stroke-width="1"/>')
    out.append(f'<rect x="{m}" y="{m}" width="{n*cell}" height="{n*cell}" fill="none" stroke="#8a93a0" stroke-width="2"/>')
    # legend
    ly = m + n * cell + 34
    out.append(f'<text x="{m}" y="{ly}" font-family="Georgia, serif" font-size="22" fill="#28303c">Winter Sampler · seed {seed} · {n}×{n} stitches</text>')
    lx = m
    ly += 30
    for layer in order:
        name, rgb = PALETTE[layer]
        hx = "#{:02x}{:02x}{:02x}".format(*rgb)
        out.append(f'<rect x="{lx}" y="{ly}" width="16" height="16" fill="{hx}"/>')
        out.append(f'<text x="{lx + 24}" y="{ly + 13}" font-family="Georgia, serif" font-size="14" fill="#40464f">{layer} · {name}</text>')
        lx += 175
    return "\n".join(out) + "\n</svg>"


# -------------------------------------------------------------------- main ---
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, help="pattern seed (same seed, same flake)")
    ap.add_argument("--smoke", action="store_true", help="self-test, writes nothing")
    args = ap.parse_args()

    if args.smoke:
        ok = True
        for seed in (1, 1224, 99999):
            occ = build_grid(seed)
            # symmetry check: mirror about the vertical axis (x -> 48 - x)
            for layer in ("A", "B", "C"):
                s = occ[layer]
                for (x, y) in list(s):
                    if (GRID - 1 - x, y) not in s:
                        ok = False
            n = GRID
            filled = sum(len(s) for s in occ.values())
            assert filled > 150, f"seed {seed}: suspiciously sparse ({filled})"
            assert len(occ["D"]) == 5, "center heart must be 5 stitches"
        if ok:
            print("smoke OK: motifs grow, are dense enough, heart intact")
            return 0
        print("smoke FAILED: mirror symmetry broken")
        return 1

    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 99999)
    occ = build_grid(seed)
    out = HERE
    chart = render_chart(seed, occ)
    prev = render_preview(seed, occ)
    chart.save(out / f"stitchery_chart_{seed}.png")
    prev.save(out / "stitchery_preview.png")
    (out / f"stitchery_chart_{seed}.svg").write_text(render_svg(seed, occ))

    filled = sum(len(s) for s in occ.values())
    print(f"seed {seed}: {filled} stitches -> chart + preview + svg written")
    return 0


if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")
    return_code = main()
    raise SystemExit(return_code)