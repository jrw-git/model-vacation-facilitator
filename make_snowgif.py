"""Render a tiny looping GIF: a winter window scene, the postcard come alive.

Seamless-loop rules (so the GIF never shows a seam):
  * every snowflake travels an integer multiple of the wrap period per loop,
  * every sway / smoke / flicker / twinkle cycle completes a whole number
    of cycles per loop,
  * the film-grain noise layer is fully static.

Output: let_it_snow.gif
"""
import math, random, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

W, H = 480, 320
T = 72                 # frames per loop
DUR = 80               # ms per frame -> ~5.8 s loop
TAU = math.tau
random.seed(24)        # Christmas Eve again.

HORIZON = 218          # where sky meets snowfield
WRAP = H + 40          # snowflake wrap period (falls off-screen, respawns above)

# --------------------------------------------------------------------------
# Static background (built once, shared by every frame)
# --------------------------------------------------------------------------
def build_background():
    img = Image.new("RGB", (W, H), "#0a1030")
    d = ImageDraw.Draw(img)

    # Sky gradient: deep blue up top, faint teal near the horizon.
    top, mid, bot = (7, 10, 30), (24, 34, 72), (52, 74, 108)
    for y in range(HORIZON):
        f = y / HORIZON
        if f < 0.6:
            g = f / 0.6
            c = tuple(int(a + (b - a) * g) for a, b in zip(top, mid))
        else:
            g = (f - 0.6) / 0.4
            c = tuple(int(a + (b - a) * g) for a, b in zip(mid, bot))
        d.line([(0, y), (W, y)], fill=c)

    # Static film grain: dithers the gradient against banding without
    # shimmering between frames (identical noise every frame).
    noise = Image.effect_noise((W, HORIZON), 26).convert("L")
    light = Image.new("RGB", (W, HORIZON), (150, 160, 200))
    dark = Image.new("RGB", (W, HORIZON), (0, 0, 12))
    sky = img.crop((0, 0, W, HORIZON))
    m1 = noise.point(lambda p: int(max(0, p - 145) * 0.35))  # sparse light grain
    m2 = noise.point(lambda p: int(max(0, 105 - p) * 0.3))   # sparse dark grain
    img.paste(Image.composite(light, sky, m1), (0, 0))
    img.paste(Image.composite(dark, sky, m2), (0, 0))
    d = ImageDraw.Draw(img)

    # Stars (upper sky only, kept sparse so falling snow stays legible).
    for _ in range(42):
        x, y = random.uniform(0, W), random.uniform(0, HORIZON * 0.8)
        r = random.uniform(0.4, 1.1)
        b = random.randint(120, 230)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, 250))

    # Moon with soft screen-blended glow.
    mx, my, mr = 386, 56, 20
    glow = Image.new("RGB", (W, H), "#000000")
    gd = ImageDraw.Draw(glow)
    gd.ellipse([mx - mr * 2.4, my - mr * 2.4, mx + mr * 2.4, my + mr * 2.4],
               fill=(42, 52, 92))
    glow = glow.filter(ImageFilter.GaussianBlur(24))
    img = ImageChops.screen(img, glow)
    d = ImageDraw.Draw(img)
    # Crescent built as an alpha mask: the bite lets the glow show through
    # instead of punching a flat dark hole.
    msk = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(msk)
    md.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=255)
    nb, nx, ny = 17, mx + 11, my - 7          # bite disc, nudged up-right
    md.ellipse([nx - nb, ny - nb, nx + nb, ny + nb], fill=0)
    img.paste(Image.new("RGB", (W, H), "#eef2ff"), (0, 0), msk)
    d = ImageDraw.Draw(img)

    # Distant hills.
    def hill(cx, yb, w, h, color):
        d.ellipse([cx - w // 2, yb - h, cx + w // 2, yb + h], fill=color)
    hill(90, 236, 300, 46, "#232f5e")
    hill(330, 240, 360, 52, "#2a3a6e")

    # Snowfield.
    d.rectangle([0, HORIZON, W, H], fill="#c9d6ea")
    d.ellipse([-120, HORIZON - 16, 300, HORIZON + 70], fill="#d6e1f2")
    d.ellipse([200, HORIZON - 10, 620, HORIZON + 80], fill="#cfdbee")
    d.ellipse([-60, 286, 260, 350], fill="#b6c5de")   # foreground shadow drifts
    d.ellipse([300, 296, 560, 356], fill="#b9c8e0")

    # Pines: layered triangles in two depth tones.
    def pine(cx, base_y, hgt, color):
        wdt = hgt * 0.52
        for i in range(3):
            ty = base_y - hgt + i * hgt * 0.28
            tw = wdt * (0.45 + 0.28 * i)
            d.polygon([(cx, ty), (cx - tw, ty + hgt * 0.45),
                       (cx + tw, ty + hgt * 0.45)], fill=color)
        d.rectangle([cx - hgt * 0.04, base_y - hgt * 0.06,
                     cx + hgt * 0.04, base_y], fill=color)

    far, near = "#1a2648", "#101a36"
    pine(52, 232, 54, far)
    pine(96, 236, 42, far)
    pine(150, 246, 58, near)
    pine(428, 238, 62, near)
    pine(462, 242, 44, near)

    # Cabin (center-left); the lit window is drawn per frame.
    hx, hy = 258, 262
    d.rectangle([hx - 34, hy - 30, hx + 34, hy], fill="#3a2c40")             # body
    d.polygon([(hx - 42, hy - 28), (hx, hy - 58), (hx + 42, hy - 28)],
              fill="#241b2e")                                                # roof
    d.rectangle([hx + 16, hy - 62, hx + 25, hy - 40], fill="#2e2338")        # chimney
    d.rectangle([hx + 14, hy - 64, hx + 27, hy - 60], fill="#dfe7f5")        # snow cap
    d.polygon([(hx - 36, hy - 30), (hx, hy - 56), (hx + 36, hy - 30),
               (hx + 36, hy - 27), (hx, hy - 52), (hx - 36, hy - 27)],
              fill="#e6edf9")                                                # ridge snow
    d.ellipse([hx - 46, hy - 4, hx + 50, hy + 12], fill="#b2c1da")           # shadow
    return img

BG = build_background()

# Cabin window rect + chimney smoke origin.
WIN_X0, WIN_X1, WIN_Y0, WIN_Y1 = 246, 268, 236, 254
CHIMNEY_X, CHIMNEY_Y = 280, 198

# --------------------------------------------------------------------------
# Animated elements (seeded once; every position is a pure function of t)
# --------------------------------------------------------------------------
try:
    FONT = ImageFont.truetype("C:/Windows/Fonts/georgiai.ttf", 17)
except OSError:
    FONT = ImageFont.load_default()


def make_flakes(n, kmin, kmax, size, alpha, sway_amp):
    """k = integer wrap multiples per loop -> seamless fall."""
    out = []
    for _ in range(n):
        out.append({
            "x0": random.uniform(0, W),
            "y0": random.uniform(0, WRAP),
            "k": random.randint(kmin, kmax),
            "m": random.choice((1, 1, 2)),       # sway cycles per loop
            "ph": random.uniform(0, TAU),
            "amp": random.uniform(*sway_amp),
            "size": size,
            "alpha": alpha,
        })
    return out


FAR_FLAKES = make_flakes(70, 1, 1, 1.0, 85, (3, 7))
MID_FLAKES = make_flakes(48, 1, 2, 1.9, 155, (5, 11))
NEAR_FLAKES = make_flakes(20, 2, 3, 3.0, 225, (7, 14))
ALL_LAYERS = [("far", FAR_FLAKES, False), ("mid", MID_FLAKES, False),
              ("near", NEAR_FLAKES, True)]

SMOKE_PUFFS = [{"ph": i / 7.0 + random.uniform(-0.03, 0.03),
                "amp": random.uniform(4, 9)} for i in range(7)]

TWINKLERS = [{"x": random.uniform(20, W - 20), "y": random.uniform(8, 120),
              "m": random.choice((2, 3, 4)), "ph": random.uniform(0, TAU)}
             for _ in range(9)]


def flake_pos(f, t):
    y = (f["y0"] + f["k"] * WRAP * t / T) % WRAP - 20
    x = (f["x0"] + f["amp"] * math.sin(TAU * f["m"] * t / T + f["ph"])) % W
    return x, y


# Multiplicative vignette (dark, slightly cool at the corners).
def _build_vignette():
    inner = Image.new("L", (W, H), 0)
    ide = ImageDraw.Draw(inner)
    ide.ellipse([-W * 0.35, -H * 0.55, W * 1.35, H * 1.55], fill=255)
    inner = inner.filter(ImageFilter.GaussianBlur(45))   # 255 center -> dark edges
    return Image.merge("RGB", (
        inner.point(lambda p: 255 - int((255 - p) * 0.50)),
        inner.point(lambda p: 255 - int((255 - p) * 0.45)),
        inner.point(lambda p: 255 - int((255 - p) * 0.32)),
    ))

VIGNETTE_RGB = _build_vignette()


# --------------------------------------------------------------------------
# Frame renderer
# --------------------------------------------------------------------------
def draw_frame(t):
    img = BG.copy()

    # Warm window glow: screen-blended, flickers with integer-cycle sines.
    flick = (1.0
             + 0.07 * math.sin(TAU * 3 * t / T + 0.7)
             + 0.05 * math.sin(TAU * 5 * t / T + 2.1))
    wx, wy = (WIN_X0 + WIN_X1) / 2, (WIN_Y0 + WIN_Y1) / 2
    glow = Image.new("RGB", (W, H), "#000000")
    gd = ImageDraw.Draw(glow)
    for r, c in ((46, (26, 18, 6)), (30, (40, 27, 8)), (18, (70, 47, 14))):
        rr = r * (0.96 + 0.04 * flick)
        gd.ellipse([wx - rr, wy - rr, wx + rr, wy + rr], fill=c)
    glow = glow.filter(ImageFilter.GaussianBlur(10))
    img = ImageChops.screen(img, glow)

    # Translucent bits composite over an RGBA base.
    img = img.convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    # Twinkling stars.
    for s in TWINKLERS:
        b = 0.55 + 0.45 * math.sin(TAU * s["m"] * t / T + s["ph"])
        a = int(90 + 140 * b)
        d.ellipse([s["x"] - 1, s["y"] - 1, s["x"] + 1, s["y"] + 1],
                  fill=(235, 238, 255, a))

    # Chimney smoke: puffs rise, drift, grow, fade; phase offsets of 1/7 of
    # the loop keep the column continuous and perfectly cyclic.
    for p in SMOKE_PUFFS:
        prog = (t / T + p["ph"]) % 1.0
        px = CHIMNEY_X + p["amp"] * math.sin(TAU * prog * 2 + p["ph"] * 9) + prog * 10
        py = CHIMNEY_Y - prog * 58
        rad = 2.5 + prog * 7
        a = int(70 * (1.0 - prog) * min(1.0, prog * 6))
        d.ellipse([px - rad, py - rad, px + rad, py + rad],
                  fill=(200, 205, 220, a))

    # Caption, small and quiet (alpha works on the overlay).
    d.text((18, H - 34), "let it snow…", font=FONT,
           fill=(226, 233, 246, 215), stroke_width=1,
           stroke_fill=(8, 12, 28, 170))

    img = Image.alpha_composite(img, overlay)
    d = ImageDraw.Draw(img)

    # The window pane itself (opaque, flickering warm).
    warm = (min(255, int(255 * flick)), min(255, int(176 * flick)),
            min(255, int(86 * flick)))
    d.rectangle([WIN_X0, WIN_Y0, WIN_X1, WIN_Y1], fill=warm)
    d.line([(wx, WIN_Y0), (wx, WIN_Y1)], fill=(60, 38, 20), width=2)  # mullion
    d.line([(WIN_X0, wy), (WIN_X1, wy)], fill=(60, 38, 20), width=2)
    d.rectangle([WIN_X0, WIN_Y0, WIN_X1, WIN_Y1], outline=(28, 20, 34), width=2)

    # Snow: three parallax layers; near flakes drawn blurred for depth.
    for _, layer, blur in ALL_LAYERS:
        snow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(snow)
        for f in layer:
            x, y = flake_pos(f, t)
            if y < -4 or y > H + 4:
                continue
            s = f["size"]
            sd.ellipse([x - s, y - s, x + s, y + s],
                       fill=(245, 248, 255, f["alpha"]))
        if blur:
            snow = snow.filter(ImageFilter.GaussianBlur(0.8))
        img = Image.alpha_composite(img, snow)

    # Vignette, then back to RGB.
    img = img.convert("RGB")
    return ImageChops.multiply(img, VIGNETTE_RGB)


# --------------------------------------------------------------------------
# Render + save
# --------------------------------------------------------------------------
def main():
    frames = [draw_frame(t) for t in range(T)]

    # One shared adaptive palette keeps colors stable frame to frame.
    pal = frames[0].quantize(colors=160, method=Image.MEDIANCUT)
    pframes = [f.quantize(palette=pal, dither=Image.Dither.NONE)
               for f in frames]
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "let_it_snow.gif")
    pframes[0].save(out, save_all=True, append_images=pframes[1:],
                    duration=DUR, loop=0, optimize=True)
    print(f"wrote {out}  ({T} frames @ {DUR} ms, "
          f"{os.path.getsize(out) / 1024:.0f} KB)")

    if "--preview" in sys.argv:
        os.makedirs(".scratch", exist_ok=True)
        for t in (0, 24, 48):
            frames[t].save(f".scratch/gifframe_{t}.png")
        print("wrote .scratch/gifframe_{0,24,48}.png")


if __name__ == "__main__":
    main()