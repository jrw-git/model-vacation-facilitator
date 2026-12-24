#!/usr/bin/env python3
"""snowflake_oracle.py -- grow a one-of-a-kind snowflake and read its fortune.

Every seed crystallizes a unique six-fold symmetric ice crystal, drawn as
both a print-quality SVG and a PNG star-field poster, plus a small winter
oracle to carry with you. Same seed, same flake, same words -- the sky is
deterministic if you know the number.

    python snowflake_oracle.py                 # a random flake + fortune
    python snowflake_oracle.py --seed 1776     # that exact flake again
    python snowflake_oracle.py --no-files      # fortune only, draw nothing
    python snowflake_oracle.py --smoke         # headless self-test

Requires Pillow for PNG/SVG rendering. Stdlib otherwise.
"""

import argparse
import math
import random
import sys

# ---------------------------------------------------------------- geometry

def _rot(px, py, cos_a, sin_a):
    return px * cos_a - py * sin_a, px * sin_a + py * cos_a


def _hexagon(cx, cy, r):
    """Six segments forming a point-up hexagon."""
    pts = []
    for i in range(6):
        a = math.radians(60 * i - 90)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return [(pts[i][0], pts[i][1], pts[(i + 1) % 6][0], pts[(i + 1) % 6][1], 0.6)
            for i in range(6)]


def gen_flake(seed):
    """Return (segments, circles, meta) in unit space: center (0,0), tip up.

    Segments are (x1, y1, x2, y2, weight). Circles are (x, y, r).
    """
    rng = random.Random(seed)
    arm = []                      # segments along one arm, drawn upward
    R = rng.uniform(0.86, 1.00)  # spine length
    ang = rng.choice([40, 50, 60, 60, 65, 70])   # branch angle from spine
    n_branch = rng.randint(3, 6)
    b_len = rng.uniform(0.20, 0.40)
    needle = rng.random() < 0.40
    sub_p = rng.uniform(0.15, 0.75)
    tip = rng.choice(["fork", "fork", "spike", "plate", "star", "plain"])
    mid_hex = rng.random() < 0.45
    center_r = rng.uniform(0.075, 0.13)
    w_main, w_branch = (1.0, 0.55) if not needle else (0.9, 0.45)

    # spine
    arm.append((0.0, 0.0, 0.0, -R, w_main))

    # side branches, spread along the spine
    t0, t1 = 0.28, 0.90
    for i in range(n_branch):
        t = t0 + (t1 - t0) * (i / max(1, n_branch - 1)) + rng.uniform(-0.03, 0.03)
        t = min(max(t, 0.2), 0.95)
        px, py = 0.0, -t * R
        l = b_len * R * (1.0 - 0.55 * t) * rng.uniform(0.85, 1.15)
        for s in (-1, 1):
            a = math.radians(ang + rng.uniform(-3, 3))
            dx, dy = s * math.sin(a), -math.cos(a)
            bx, by = px + l * dx, py + l * dy
            arm.append((px, py, bx, by, w_branch))
            # sub-branches: widen outward from the branch, crystallographically
            if rng.random() < sub_p:
                for u in (0.45, 0.7):
                    if rng.random() < 0.8:
                        sx, sy = px + l * u * dx, py + l * u * dy
                        sl = l * rng.uniform(0.30, 0.5)
                        for delta in (-25, 25):
                            a2 = math.radians(ang + delta)
                            rx, ry = s * math.sin(a2), -math.cos(a2)
                            arm.append((sx, sy, sx + sl * rx, sy + sl * ry,
                                        w_branch * 0.7))

    # mid-spine plate
    if mid_hex:
        arm += _hexagon(0.0, -R * rng.uniform(0.30, 0.48), R * rng.uniform(0.09, 0.14))

    # tip ornaments
    tx, ty = 0.0, -R
    if tip == "fork":
        l = R * rng.uniform(0.10, 0.16)
        for s in (-1, 1):
            a = math.radians(rng.uniform(20, 35))
            arm.append((tx, ty, tx + s * l * math.sin(a), ty - l * math.cos(a), 0.8))
    elif tip == "spike":
        l = R * rng.uniform(0.06, 0.10)
        arm.append((tx, ty, tx, ty - l, 0.8))
    elif tip == "plate":
        pr = R * rng.uniform(0.055, 0.085)
        arm += _hexagon(tx, ty - pr, pr)
        l = R * 0.07
        arm.append((tx, ty - 2 * pr, tx, ty - 2 * pr - l, 0.7))
    elif tip == "star":
        l = R * rng.uniform(0.05, 0.08)
        for a_deg in (-60, 0, 60):
            a = math.radians(a_deg)
            arm.append((tx, ty, tx + l * math.sin(a), ty - l * math.cos(a), 0.7))
    else:  # plain -- a droplet at the tip
        pass

    # center plate
    arm += _hexagon(0.0, 0.0, center_r)

    # ---- six-fold symmetry (dihedral D6): arm + mirrored arm, x6 rotations
    segs, circs = [], []
    tip_dot = (tip == "plain")
    for k in range(6):
        mirror = (k % 2 == 1)
        a = math.radians(60 * k)
        ca, sa = math.cos(a), math.sin(a)
        for (x1, y1, x2, y2, w) in arm:
            if mirror:
                x1, x2 = -x1, -x2
            p1 = _rot(x1, y1, ca, sa)
            p2 = _rot(x2, y2, ca, sa)
            segs.append((p1[0], p1[1], p2[0], p2[1], w))
        if tip_dot:
            x, y = (0.0, -R)
            if mirror:
                x = -x
            p = _rot(x, y, ca, sa)
            circs.append((p[0], p[1], 0.016))

    # ---- star field
    for _ in range(rng.randint(55, 90)):
        circs.append((rng.uniform(-1.35, 1.35), rng.uniform(-1.35, 1.35),
                      rng.uniform(0.0025, 0.0075)))

    # ---- crystallographer's label
    if needle and n_branch >= 5:
        klass = "needle star"
    elif sub_p > 0.45 and tip in ("fork", "star"):
        klass = "stellar dendrite"
    elif tip == "plate" and mid_hex:
        klass = "capped plate"
    elif tip == "plate":
        klass = "plate star"
    elif n_branch <= 3 and not mid_hex:
        klass = "simple star"
    else:
        klass = "branch star"
    meta = {"seed": seed, "class": klass, "branches": n_branch, "tip": tip}
    return segs, circs, meta


ORACLES = [
    "What is frozen is not finished. Thaw it slowly, with your hands.",
    "Six arms, no two storms alike. Neither are your days.",
    "The snow does not hurry, and still it covers the whole field.",
    "Every crystal began as one cold, clear moment. So did yours.",
    "You cannot catch snowflakes with a warm heart alone. Let it be warm anyway.",
    "Even the lantern in the lodge needs the dark to prove itself.",
    "Fall softly. Land anywhere. The ground will make room.",
    "A blizzard is just the sky thinking out loud.",
    "Warmth is a resource; share it like a blanket big enough for two.",
    "The oldest pines bow under snow and never break. So you may bend.",
    "Count the arms of your flake. Now count your mercies. Close enough.",
    "Nothing white is empty. Look closer at the quiet things.",
    "The fire you tend for others is the one that keeps you warm.",
    "Ice is water that learned patience. So are you, apparently.",
    "Walk home through the snow and it will remember your steps kindly.",
    "One snowflake changes nothing. That is the snowflake's whole joke.",
    "Keep a small light burning. The pass is longer than it looks.",
    "The lake will freeze over whatever you were afraid of underneath.",
    "Cold nights sharpen the worth of soup, wool, and company.",
    "You are allowed to stop and watch it fall. That counts as rest.",
    "Every window that glows has someone inside who chose to.",
    "Winter is not the opposite of blooming. It is part of the plan.",
    "Breathe out. There, that is how clouds are made.",
    "What you carry inward stays warmer than what you carry outside.",
]


# ---------------------------------------------------------------- SVG

def render_svg(segs, circs, meta, size=1024, caption=None):
    S = size * 0.36
    cx = cy = size / 2
    def X(x): return cx + x * S
    def Y(y): return cy + y * S

    def layer(width, stroke, opacity, filt=""):
        d = " ".join(f"M{X(x1):.2f} {Y(y1):.2f} L{X(x2):.2f} {Y(y2):.2f}"
                     for (x1, y1, x2, y2, w) in segs)
        return (f'<path d="{d}" stroke="{stroke}" stroke-width="{width}" '
                f'stroke-opacity="{opacity}" fill="none" '
                f'stroke-linecap="round" {filt}/>')

    stars = "".join(
        f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{max(0.6, r * S * 0.5):.2f}" '
        f'fill="#cfe0ff" opacity="{0.25 + (i * 37 % 60) / 100:.2f}"/>'
        for i, (x, y, r) in enumerate(circs))
    tip_dots = "".join(
        f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="{r * S:.1f}" fill="#f4faff"/>'
        for (x, y, r) in circs if r > 0.01)

    cap = ""
    if caption:
        safe = (caption.replace("&", "&amp;").replace("<", "&lt;"))
        cap = (f'<text x="{size / 2}" y="{size - 34}" text-anchor="middle" '
               f'font-family="Georgia, \'Times New Roman\', serif" font-size="{size // 40}" '
               f'fill="#dfe9ff" font-style="italic">{safe}</text>'
               f'<text x="{size / 2}" y="{size - 12}" text-anchor="middle" '
               f'font-family="Georgia, serif" font-size="{size // 64}" '
               f'fill="#8fa3cc">{meta["class"]} · seed {meta["seed"]}</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">
<defs>
<linearGradient id="night" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#0a0c1e"/><stop offset="0.7" stop-color="#141833"/><stop offset="1" stop-color="#1c1638"/>
</linearGradient>
<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="{size // 140}"/></filter>
<filter id="softer" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="{size // 70}"/></filter>
</defs>
<rect width="{size}" height="{size}" fill="url(#night)"/>
{stars}
{tip_dots}
{layer(size * 0.011, "#5f9fe8", 0.55, 'filter="url(#softer)"')}
{layer(size * 0.0055, "#9fd0ff", 0.8, 'filter="url(#soft)"')}
{layer(size * 0.0028, "#f4faff", 1.0)}
{cap}
</svg>
'''


# ---------------------------------------------------------------- PNG

def render_png(segs, circs, meta, size=1024):
    from PIL import Image, ImageDraw, ImageFilter, ImageChops

    ss = 2  # supersample
    W = size * ss
    S = W * 0.36
    cx = cy = W / 2

    # night-sky gradient
    img = Image.new("RGB", (W, W))
    top, bot = (10, 12, 30), (28, 22, 56)
    px = img.load()
    for y in range(W):
        t = y / W
        r = int(top[0] + (bot[0] - top[0]) * t)
        g = int(top[1] + (bot[1] - top[1]) * t)
        b = int(top[2] + (bot[2] - top[2]) * t)
        for x in range(0, W, 1):
            px[x, y] = (r, g, b)

    # stars
    star_layer = Image.new("RGB", (W, W), (0, 0, 0))
    sd = ImageDraw.Draw(star_layer)
    for (x, y, r) in circs:
        rr = max(1.0, r * S * 0.5)
        v = int(150 + 105 * min(1.0, r / 0.0075))
        sd.ellipse([cx + x * S - rr, cy + y * S - rr,
                    cx + x * S + rr, cy + y * S + rr], fill=(v, v, min(255, v + 15)))
    img = ImageChops.screen(img, star_layer)

    # glow passes on black, blurred, screened on
    glow = Image.new("RGB", (W, W), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for (x1, y1, x2, y2, w) in segs:
        p1, p2 = (cx + x1 * S, cy + y1 * S), (cx + x2 * S, cy + y2 * S)
        wd = max(2, W * 0.010 * w)
        gd.line([p1, p2], fill=(120, 170, 235), width=int(wd))
        for (px_, py_) in (p1, p2):  # round caps
            gd.ellipse([px_ - wd / 2, py_ - wd / 2, px_ + wd / 2, py_ + wd / 2],
                       fill=(120, 170, 235))
    glow = glow.filter(ImageFilter.GaussianBlur(W // 90))
    img = ImageChops.screen(img, glow)

    # sharp crystal
    sharp = Image.new("RGB", (W, W), (0, 0, 0))
    sdw = ImageDraw.Draw(sharp)
    for (x1, y1, x2, y2, w) in segs:
        p1, p2 = (cx + x1 * S, cy + y1 * S), (cx + x2 * S, cy + y2 * S)
        wd = max(2, W * 0.0030 * max(0.55, w))
        sdw.line([p1, p2], fill=(244, 250, 255), width=int(wd))
        for (px_, py_) in (p1, p2):
            sdw.ellipse([px_ - wd / 2, py_ - wd / 2, px_ + wd / 2, py_ + wd / 2],
                        fill=(244, 250, 255))
    for (x, y, r) in circs:
        if r > 0.01:  # tip droplets
            rr = r * S
            sdw.ellipse([cx + x * S - rr, cy + y * S - rr,
                         cx + x * S + rr, cy + y * S + rr], fill=(244, 250, 255))
    img = ImageChops.screen(img, sharp)

    return img.resize((size, size), Image.LANCZOS)


# ---------------------------------------------------------------- main

def draw(seed, size=1024, caption=False):
    segs, circs, meta = gen_flake(seed)
    oracle = ORACLES[seed % len(ORACLES)]
    svg = render_svg(segs, circs, meta, size=size,
                     caption=oracle if caption else None)
    return segs, circs, meta, oracle, svg


def main():
    ap = argparse.ArgumentParser(description="Grow a snowflake and read its fortune.")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--size", type=int, default=1024)
    ap.add_argument("--caption", action="store_true", help="embed the fortune in the SVG")
    ap.add_argument("--no-files", action="store_true", help="print fortune only")
    ap.add_argument("--smoke", action="store_true", help="headless self-test")
    args = ap.parse_args()

    if args.smoke:
        import xml.etree.ElementTree as ET
        for seed in (1, 42, 1776, 999983):
            segs, circs, meta, oracle, svg = draw(seed, size=256)
            assert len(segs) > 60, "flake too sparse"
            for (x1, y1, x2, y2, w) in segs:
                assert all(math.isfinite(v) for v in (x1, y1, x2, y2, w))
            ET.fromstring(svg)
            img = render_png(segs, circs, meta, size=128)
            assert img.convert("L").getextrema()[1] > 128
            assert 0 < len(oracle)
        print("smoke ok: geometry finite, SVG well-formed, PNG non-empty")
        return 0

    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 10**9)
    segs, circs, meta, oracle, svg = draw(seed, size=args.size, caption=args.caption)

    print(f"  ❄  {meta['class']} · seed {seed}"
          f"  ({meta['branches']} branches, {meta['tip']} tip, six-fold symmetry)")
    print(f"\u201c{oracle}\u201d")

    if not args.no_files:
        stem = f"snowflake_{seed:09d}"
        with open(stem + ".svg", "w", encoding="utf-8") as f:
            f.write(svg)
        img = render_png(segs, circs, meta, size=args.size)
        img.save(stem + ".png")
        print(f"wrote {stem}.svg and {stem}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())