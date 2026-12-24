#!/usr/bin/env python3
"""
make_quilling.py — grow a quilled-paper snowflake.

Quilling is the slow craft of rolling thin paper strips into coils, folds,
and teardrops, then gluing them onto card. This script "quills" a snowflake
the same way: a seed decides the arm design (spine, petals, forked curls,
tip coil, beads), one arm is built from shaded paper tubes, rotated six
times around a center coil, and dropped onto midnight-blue card stock with
a soft shadow and a scatter of paper-dust snow.

Usage:
    python make_quilling.py               # random flake
    python make_quilling.py --seed 1225  # reproducible flake
    python make_quilling.py --smoke      # headless self-test
"""

import argparse
import math
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# ---------------------------------------------------------------- palettes

PAPER = (243, 240, 231)
PAPER_HI = (255, 255, 251)
PAPER_LO = (198, 206, 218)
PAPER_DEEP = (148, 161, 181)

ACCENTS = [
    ("frost", (166, 203, 234), (214, 234, 248), (110, 148, 182)),
    ("pale gold", (229, 199, 141), (247, 228, 186), (168, 138, 88)),
    ("ember red", (198, 76, 58), (228, 132, 112), (128, 46, 38)),
]

CARD = (15, 20, 36)
CARD_HI = (26, 34, 56)


# ------------------------------------------------------------- geometry

def spiral_pts(cx, cy, r0, r1, turns, a0, n=360):
    """Archimedean spiral points, angle a0 + t, radius r0 -> r1."""
    pts = []
    th_max = turns * 2 * math.pi
    for i in range(n + 1):
        t = i / n
        th = a0 + t * th_max
        r = r0 + (r1 - r0) * t
        pts.append((cx + r * math.cos(th), cy + r * math.sin(th)))
    return pts


def petal_pts(base, ang, length, width, n=60):
    """Teardrop polygon: base point, direction ang (radians), tip at length."""
    ca, sa = math.cos(ang), math.sin(ang)
    left, right = [], []
    for i in range(n + 1):
        t = i / n
        w = width * (t ** 0.55) * ((1 - t) ** 0.75) * 2.6
        d = length * t
        left.append((base[0] + d * ca - w * sa, base[1] + d * sa + w * ca))
        right.append((base[0] + d * ca + w * sa, base[1] + d * sa - w * ca))
    return left + right[::-1]


def curl_pts(base, ang, sweep, length, curl_turns, n=240):
    """A strip leaving `base` at angle `ang`, bending, ending in a tight curl.

    The end coil winds around a FIXED center placed perpendicular to the
    travel direction, so the spiral stays tangent-continuous with the run.
    """
    split = int(n * 0.62)
    run = length * 0.62
    pts = []
    for i in range(split + 1):
        u = i / split
        a = ang + sweep * (u ** 1.7)
        d = run * u
        pts.append((base[0] + d * math.cos(a), base[1] + d * math.sin(a)))
    # fixed coil center, perpendicular to the exit direction
    last = pts[-1]
    a_end = ang + sweep
    s = 1 if sweep > 0 else -1
    coil_r = length * 0.11
    cx = last[0] + coil_r * math.cos(a_end + math.pi / 2 * s)
    cy = last[1] + coil_r * math.sin(a_end + math.pi / 2 * s)
    a0 = a_end - s * math.pi / 2
    for i in range(1, n - split + 1):
        u = i / (n - split)
        r = coil_r * (1 - 0.35 * u)
        a = a0 + s * u * curl_turns * 2 * math.pi
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# ---------------------------------------------------------- paper stamps

def stamp(layer_draw, pts, radii, color, dx=0.0, dy=0.0):
    """Draw a tapered 'paper tube' as stamped discs (antialiased via SS)."""
    for (x, y), r in zip(pts, radii):
        layer_draw.ellipse(
            [x + dx - r, y + dy - r, x + dx + r, y + dy + r], fill=color
        )


def tube(layer_draw, pts, width, pal, taper_end=0.55):
    """Three-pass shaded tube: under-shadow, body, rim highlight."""
    n = len(pts)
    radii = []
    for i in range(n):
        t = i / (n - 1) if n > 1 else 0
        radii.append(max(width * 0.5 * (1 - (1 - taper_end) * t), width * 0.14))
    lo, hi, _ = pal
    off = width * 0.16
    stamp(layer_draw, pts, radii, lo, off, off * 1.5)          # body underside
    stamp(layer_draw, pts, [r * 0.92 for r in radii], pal[0])  # paper body
    stamp(layer_draw, pts, [r * 0.38 for r in radii],
          hi, -off * 0.55, -off * 0.8)                          # rim highlight


def coil(layer_draw, cx, cy, r0, r1, turns, width, pal, a0=0.0):
    pts = spiral_pts(cx, cy, r0, r1, turns, a0)
    tube(layer_draw, pts, width, pal)


def petal(layer_draw, base, ang, length, width, pal):
    poly = petal_pts(base, ang, length, width)
    lo, hi = pal[0], pal[1]
    off = width * 0.10
    layer_draw.polygon([(x + off, y + off * 1.6) for x, y in poly], fill=pal[2])
    layer_draw.polygon(poly, fill=lo)
    # highlight: shrink toward centroid, nudge toward the light
    mx = sum(x for x, _ in poly) / len(poly) - off * 0.6
    my = sum(y for _, y in poly) / len(poly) - off * 1.0
    inner = [(mx + (x - mx) * 0.48, my + (y - my) * 0.48) for x, y in poly]
    layer_draw.polygon(inner, fill=hi)


def bead(layer_draw, cx, cy, r, pal):
    layer_draw.ellipse([cx - r, cy - r * 0.6, cx + r, cy + r * 1.4], fill=pal[2])
    layer_draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=pal[0])
    layer_draw.ellipse([cx - r * 0.55, cy - r * 0.75, cx + r * 0.35, cy + r * 0.15],
                       fill=pal[1])


# ------------------------------------------------------------ the design

def design_arm(rng, R, paper_pal):
    """Return a list of draw ops for one arm (drawn pointing up, origin 0,0)."""
    accent = rng.choice(ACCENTS[:2]) if rng.random() < 0.75 else rng.choice(ACCENTS)
    acc_pal = (accent[1], accent[2], accent[3])
    ops = []

    # spine: tapered tube from center outward
    spine_len = R * rng.uniform(0.27, 0.31)
    spine = [(0, -d) for d in np.linspace(0, spine_len, 90)]
    ops.append(("tube", spine, R * 0.020, paper_pal))

    # beads hugging the spine
    for d in (0.10, 0.21):
        ops.append(("bead", (rng.uniform(-1, 1) * R * 0.006, -R * d),
                    R * rng.uniform(0.010, 0.014), acc_pal))

    # petal pair, fanned wide so both read as separate papers
    p_ang = math.radians(rng.uniform(22, 31))
    p_len = R * rng.uniform(0.12, 0.15)
    p_base = (0, -R * rng.uniform(0.115, 0.135))
    for s in (-1, 1):
        ops.append(("petal", p_base, -math.pi / 2 + s * p_ang,
                    p_len, p_len * rng.uniform(0.28, 0.34),
                    paper_pal if s < 0 else acc_pal))

    # forked curls from mid-spine, ending in small coils
    f_base = (0, -spine_len)
    f_len = R * rng.uniform(0.115, 0.14)
    for s in (-1, 1):
        ops.append(("curl", f_base, -math.pi / 2 + s * math.radians(rng.uniform(24, 38)),
                    s * rng.uniform(0.8, 1.2), f_len, rng.uniform(0.8, 1.1),
                    R * rng.uniform(0.012, 0.016), paper_pal))

    # tip coil on the spine, with a tiny tail
    t_r = R * rng.uniform(0.045, 0.058)
    ops.append(("coil", (0, -spine_len - t_r * 0.9), t_r * 0.16, t_r,
                rng.uniform(2.4, 3.0), R * rng.uniform(0.016, 0.019), acc_pal))
    tail_a = -math.pi / 2 + rng.uniform(-0.4, 0.4)
    ops.append(("curl", (0, -spine_len - t_r * 1.8), tail_a,
                rng.choice((-1, 1)), R * 0.05, 0.9, R * 0.010, paper_pal))
    return ops


def draw_ops(ops, layer_draw, ox, oy):
    for op in ops:
        if op[0] == "tube":
            _, pts, w, pal = op
            tube(layer_draw, [(x + ox, y + oy) for x, y in pts], w, pal)
        elif op[0] == "bead":
            _, (x, y), r, pal = op
            bead(layer_draw, x + ox, y + oy, r, pal)
        elif op[0] == "petal":
            _, base, ang, ln, wd, pal = op
            petal(layer_draw, (base[0] + ox, base[1] + oy), ang, ln, wd, pal)
        elif op[0] == "curl":
            _, base, ang, sweep, ln, turns, w, pal = op
            pts = curl_pts((base[0] + ox, base[1] + oy), ang, sweep, ln, turns)
            tube(layer_draw, pts, w, pal)
        elif op[0] == "coil":
            _, (x, y), r0, r1, turns, w, pal = op
            coil(layer_draw, x + ox, y + oy, r0, r1, turns, w, pal,
                 a0=random.uniform(0, 6.28))


# ------------------------------------------------------------- background

def cardstock(size, rng):
    """Midnight card with fiber noise, vignette, and paper-dust snow."""
    small = [[rng.random() for _ in range(size // 4)] for _ in range(size // 4)]
    noise_img = Image.fromarray(np.array(small) * 255).resize((size, size), Image.BILINEAR)
    n = np.asarray(noise_img, dtype=float) / 255.0 - 0.5
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.sqrt((xx - size / 2) ** 2 + (yy - size / 2) ** 2) / (size * 0.72)
    vign = np.clip(1.0 - 0.55 * d ** 2.2, 0, 1)
    lum = 1.0 + n * 0.16
    # brighter toward the middle: blend CARD -> CARD_HI by vignette
    img = np.zeros((size, size, 3), dtype=float)
    for c in range(3):
        base = CARD[c] + (CARD_HI[c] - CARD[c]) * vign
        img[..., c] = base * lum
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")

    # paper-dust snow: faint flecks, denser near the flake
    dr = ImageDraw.Draw(out, "RGBA")
    for _ in range(240):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        r = rng.uniform(0.6, 2.0)
        a = int(rng.uniform(18, 70) * (1.0 - min(d[int(y), int(x)], 1.0) * 0.6))
        dr.ellipse([x - r, y - r, x + r, y + r], fill=(235, 240, 250, a))
    return out


# ---------------------------------------------------------------- render

def render(seed, size=1400, ss=2):
    random.seed(seed)  # coil start angles in draw_ops use the global RNG
    rng = random.Random(seed)
    W = size * ss
    cx, cy = W / 2, W * 0.48
    R = W * 0.82  # arm reach is ~0.46R, so the flake spans ~76% of the card

    paper_pal = (PAPER_LO, PAPER_HI, PAPER_DEEP)
    ops = design_arm(rng, R, paper_pal)

    flake = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(flake)
    for k in range(6):
        ang = math.radians(60 * k)
        dx, dy = math.sin(ang) * 0, 0
        # rotate arm points manually around (cx, cy)
        rot_ops = []
        ca, sa = math.cos(ang), math.sin(ang)
        for op in ops:
            if op[0] == "tube":
                _, pts, w, pal = op
                rot_ops.append(("tube",
                                [(cx + x * ca - y * sa, cy + x * sa + y * ca)
                                 for x, y in pts], w, pal))
            elif op[0] in ("bead", "petal"):
                x, y = (op[1] if op[0] == "bead" else op[1])
                rx, ry = cx + x * ca - y * sa, cy + x * sa + y * ca
                rot_ops.append(op if op[0] == "bead"
                               else ("petal", (rx, ry), op[2] + ang, op[3], op[4], op[5]))
                if op[0] == "bead":
                    rot_ops[-1] = ("bead", (rx, ry), op[2], op[3])
            elif op[0] == "curl":
                _, base, a, sweep, ln, turns, w, pal = op
                rx, ry = cx + base[0] * ca - base[1] * sa, cy + base[0] * sa + base[1] * ca
                rot_ops.append(("curl", (rx, ry), a + ang, sweep, ln, turns, w, pal))
            elif op[0] == "coil":
                _, (bx, by), r0, r1, turns, w, pal = op
                rx, ry = cx + bx * ca - by * sa, cy + bx * sa + by * ca
                rot_ops.append(("coil", (rx, ry), r0, r1, turns, w, pal))
        draw_ops(rot_ops, d, 0, 0)

    # center: big coil + ring of beads
    accent = rng.choice(ACCENTS[:2]) if rng.random() < 0.8 else rng.choice(ACCENTS)
    acc_pal = (accent[1], accent[2], accent[3])
    c_r = R * 0.075
    coil(d, cx, cy, c_r * 0.15, c_r, rng.uniform(2.6, 3.2), R * 0.024, acc_pal)
    for k in range(6):
        a = math.radians(60 * k + 30)
        bx, by = cx + R * 0.105 * math.cos(a), cy + R * 0.105 * math.sin(a)
        b_r = R * 0.020
        coil(d, bx, by, b_r * 0.2, b_r, 1.6, R * 0.009, paper_pal, a0=a)

    bg = cardstock(size, random.Random(seed + 1)).resize((W, W), Image.LANCZOS)

    # soft drop shadow from the flake's alpha
    alpha = flake.split()[3]
    sh = alpha.filter(ImageFilter.GaussianBlur(W * 0.004))
    shadow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    shadow.putalpha(sh.point(lambda v: int(v * 0.55)))
    shadow_layer = Image.new("RGBA", (W, W), (6, 8, 16, 255))
    shadow_layer.putalpha(shadow.split()[3])

    out = bg.convert("RGBA")
    out.alpha_composite(shadow_layer, (int(W * 0.004), int(W * 0.007)))
    out.alpha_composite(flake)
    out = out.convert("RGB").resize((size, size), Image.LANCZOS)

    # paper grain: fine fiber noise confined to the papered pixels
    a_np = np.asarray(flake.split()[3].resize((size, size), Image.LANCZOS),
                      dtype=float) / 255.0
    g_rng = random.Random(seed + 2)
    g_small = [[g_rng.random() for _ in range(size // 3)] for _ in range(size // 3)]
    grain = np.asarray(
        Image.fromarray(np.array(g_small) * 255).resize((size, size), Image.BILINEAR),
        dtype=float) / 255.0 - 0.5
    arr = np.asarray(out, dtype=float)
    arr += (grain * 16.0 * a_np)[..., None]
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

    # tiny caption, if a script-ish font exists
    try:
        import glob
        fonts = glob.glob("C:/Windows/Fonts/*.ttf")
        pref = [f for f in fonts if any(
            k in f.lower() for k in ("segoesc", "script", "vladimir", "dancing"))]
        if pref:
            cd = ImageDraw.Draw(out)
            cd.text((size / 2, size * 0.95), "hand-rolled · one of one · seed %d" % seed,
                    font=_font(pref[0], int(size * 0.028)),
                    fill=(168, 180, 198), anchor="mm")
    except Exception:
        pass
    return out


def _font(path, px):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(path, px)
    except Exception:
        return ImageFont.load_default()


def smoke():
    img = render(seed=7, size=280, ss=1)
    a = np.asarray(img.convert("L"), dtype=float)
    assert a.shape == (280, 280)
    assert np.isfinite(a).all()
    # flake should cover a meaningful but not dominant slice of the frame
    bright = (a > 120).mean()
    assert 0.02 < bright < 0.45, f"flake coverage looks wrong: {bright:.3f}"
    # deterministic: same seed -> same pixels
    b = render(seed=7, size=140, ss=1)
    c = render(seed=7, size=140, ss=1)
    assert list(b.getdata()) == list(c.getdata()), "render is not seed-deterministic"
    print("smoke ok: coverage %.1f%%, deterministic" % (bright * 100))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--size", type=int, default=1400)
    ap.add_argument("--out", type=str, default=None)
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    if args.smoke:
        smoke()
        return
    seed = args.seed if args.seed is not None else random.SystemRandom().randint(0, 99999)
    out = args.out or f"quilled_snowflake_{seed:05d}.png"
    render(seed, size=args.size).save(out)
    print(f"grew flake seed {seed} -> {out}")


if __name__ == "__main__":
    main()