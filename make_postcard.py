"""Render a cozy winter postcard: 'let it snow...' edition."""
import math, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

W, H = 1200, 800
random.seed(24)  # Christmas Eve, day 24.

img = Image.new("RGB", (W, H), "#0a1030")
d = ImageDraw.Draw(img)

# --- Sky gradient -----------------------------------------------------------
top = (6, 9, 28)
bot = (34, 48, 100)
for y in range(H):
    f = y / H
    c = tuple(int(a + (b - a) * f) for a, b in zip(top, bot))
    d.line([(0, y), (W, y)], fill=c)

# --- Stars ------------------------------------------------------------------
for _ in range(160):
    x, y = random.uniform(0, W), random.uniform(0, H * 0.65)
    r = random.uniform(0.5, 1.8)
    b = random.randint(160, 255)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(b, b, 255))

# --- Moon with soft glow (additive/screen so it lightens, never darkens) ---
mx, my, mr = 950, 140, 58
glow = Image.new("RGB", (W, H), "#000000")
gd = ImageDraw.Draw(glow)
gd.ellipse([mx - mr*2.2, my - mr*2.2, mx + mr*2.2, my + mr*2.2], fill=(45, 55, 95))
glow = glow.filter(ImageFilter.GaussianBlur(55))
img = ImageChops.screen(img, glow)
d = ImageDraw.Draw(img)
d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill="#eef2ff")
# Crescent bite matched to the local sky color at that height.
d.ellipse([mx - mr + 24, my - mr - 10, mx + mr + 34, my + mr - 16], fill=(13, 18, 48))

# --- Hills -------------------------------------------------------------------
def hill(cx, yb, w, h, color):
    d.ellipse([cx - w//2, yb - h, cx + w//2, yb + h], fill=color)

hill(300, 560, 900, 160, "#2c3c74")
hill(900, 580, 1000, 180, "#37498a")

# --- Ground snow -------------------------------------------------------------
d.rectangle([0, 590, W, H], fill="#e9effc")
d.ellipse([-200, 545, 600, 665], fill="#f2f5fe")
d.ellipse([500, 555, 1400, 685], fill="#edf2fd")
# faint cool shadows on the snow
d.ellipse([hx - 260, hy - 8, hx + 200, hy + 46], fill=(205, 216, 240)) if False else None

# --- House -------------------------------------------------------------------
hx, hy = 330, 585  # base center
s = 150
# grounding shadow
SH = (198, 210, 236)
d.ellipse([hx - s*0.75, hy - 12, hx + s*0.85, hy + 30], fill=SH)
d.ellipse([hx - s*0.6, hy - 8, hx + s*0.7, hy + 24], fill=(210, 220, 242))
# body
d.rectangle([hx - s//2, hy - s*0.6, hx + s//2, hy], fill="#54384f")
# roof
d.polygon([(hx - s*0.65, hy - s*0.55), (hx, hy - s*1.15), (hx + s*0.65, hy - s*0.55)], fill="#38253d")
# snow on roof
d.line([(hx - s*0.60, hy - s*0.57), (hx, hy - s*1.10), (hx + s*0.60, hy - s*0.57)],
       fill="#eef3ff", width=14, joint="curve")
# warm windows with glow
win_glow = Image.new("RGB", (W, H), "#000000")
wgd = ImageDraw.Draw(win_glow)
wins = [(hx - s*0.32, hy - s*0.45, 34), (hx + s*0.10, hy - s*0.45, 34)]
for (wx, wy, ws) in wins:
    wgd.rectangle([wx - 22, wy - 22, wx + ws + 22, wy + ws + 22], fill=(150, 100, 35))
win_glow = win_glow.filter(ImageFilter.GaussianBlur(24))
img = ImageChops.screen(img, win_glow)
d = ImageDraw.Draw(img)
for (wx, wy, ws) in wins:
    d.rectangle([wx, wy, wx + ws, wy + ws], fill="#ffc86e")
    d.line([(wx + ws//2, wy), (wx + ws//2, wy + ws)], fill="#54384f", width=4)
    d.line([(wx, wy + ws//2), (wx + ws, wy + ws//2)], fill="#54384f", width=4)
# door
d.rectangle([hx - 14, hy - 46, hx + 14, hy], fill="#2b1e32")
# chimney + smoke
d.rectangle([hx + s*0.28, hy - s*1.0, hx + s*0.28 + 22, hy - s*0.62], fill="#38253d")
smoke = Image.new("L", (W, H), 0)
sd = ImageDraw.Draw(smoke)
for i in range(9):
    r = 10 + i * 4
    sx = hx + s*0.28 + 11 + i * 10 + math.sin(i) * 8
    sy = hy - s*1.05 - i * 26
    sd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=90 - i * 8)
smoke = smoke.filter(ImageFilter.GaussianBlur(6))
smoke_rgb = Image.new("RGB", (W, H), (210, 215, 235))
img = Image.composite(smoke_rgb, img, smoke.point(lambda p: min(p, 60)))
d = ImageDraw.Draw(img)

# --- Pine tree ----------------------------------------------------------------
tx, ty = 830, 600
ts = 190
d.ellipse([tx - ts*0.7, ty - 10, tx + ts*0.75, ty + 26], fill=SH)
d.rectangle([tx - 12, ty - 40, tx + 12, ty], fill="#3a281c")
for i in range(3):
    tyy = ty - 30 - i * ts * 0.30
    tw = ts * (0.60 - i * 0.15)
    col = "#1e4c39" if i % 2 == 0 else "#276249"
    d.polygon([(tx - tw, tyy), (tx, tyy - ts * 0.5), (tx + tw, tyy)], fill=col)
    d.line([(tx - tw * 0.85, tyy - 6), (tx, tyy - ts * 0.46), (tx + tw * 0.85, tyy - 6)],
           fill="#e8eefc", width=8, joint="curve")
# star
d.polygon([(tx, ty - 30 - 2*ts*0.30 - ts*0.5 - 26),
           (tx - 8, ty - 30 - 2*ts*0.30 - ts*0.5 + 2),
           (tx + 8, ty - 30 - 2*ts*0.30 - ts*0.5 + 2)], fill="#ffe08a")
star_glow = Image.new("RGB", (W, H), "#000000")
sgd = ImageDraw.Draw(star_glow)
sy0 = ty - 30 - 2*ts*0.30 - ts*0.5
sgd.ellipse([tx - 40, sy0 - 50, tx + 40, sy0 + 20], fill=(90, 75, 30))
star_glow = star_glow.filter(ImageFilter.GaussianBlur(18))
img = ImageChops.screen(img, star_glow)
d = ImageDraw.Draw(img)

# --- Snowman ------------------------------------------------------------------
sx2, sy2 = 570, 648
d.ellipse([sx2 - 50, sy2 + 18, sx2 + 58, sy2 + 44], fill=SH)
# clean white balls with a thin cool outline so they sit on the snow
d.ellipse([sx2 - 40, sy2 - 40, sx2 + 40, sy2 + 40], fill="#fdfeff", outline=(168, 184, 222), width=2)
d.ellipse([sx2 - 28, sy2 - 90, sx2 + 28, sy2 - 34], fill="#fdfeff", outline=(168, 184, 222), width=2)
d.ellipse([sx2 - 20, sy2 - 126, sx2 + 20, sy2 - 86], fill="#fdfeff", outline=(168, 184, 222), width=2)
d.ellipse([sx2 - 10, sy2 - 114, sx2 - 4, sy2 - 108], fill="#20242e")
d.ellipse([sx2 + 4, sy2 - 114, sx2 + 10, sy2 - 108], fill="#20242e")
d.polygon([(sx2, sy2 - 105), (sx2 + 20, sy2 - 101), (sx2, sy2 - 98)], fill="#e8813a")
d.arc([sx2 - 26, sy2 - 96, sx2 + 26, sy2 - 68], 15, 165, fill="#c0463f", width=9)
d.line([(sx2 + 16, sy2 - 78), (sx2 + 26, sy2 - 60)], fill="#c0463f", width=9)

# --- Snowflakes -----------------------------------------------------------------
flake_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
fd = ImageDraw.Draw(flake_layer)
for _ in range(140):
    x, y = random.uniform(0, W), random.uniform(0, H * 0.9)
    r = random.uniform(1, 4)
    a = random.randint(120, 230)
    fd.ellipse([x - r, y - r, x + r, y + r], fill=(245, 248, 255, a))
flake_layer = flake_layer.filter(ImageFilter.GaussianBlur(0.6))
img = img.convert("RGBA")
img = Image.alpha_composite(img, flake_layer)
d = ImageDraw.Draw(img)

# --- Caption --------------------------------------------------------------------
try:
    font_big = ImageFont.truetype("Georgia Italic", 64) if False else ImageFont.truetype(
        "C:/Windows/Fonts/georgiaz.ttf", 58)
    font_small = ImageFont.truetype("C:/Windows/Fonts/georgia.ttf", 22)
except OSError:
    font_big = ImageFont.load_default()
    font_small = ImageFont.load_default()

text = "let it snow\u2026"
bbox = d.textbbox((0, 0), text, font=font_big)
tw_ = bbox[2] - bbox[0]
tx0 = W//2 - tw_//2
# soft shadow pass
d.text((tx0 + 2, 70 + 2), text, font=font_big, fill=(10, 14, 40))
d.text((tx0, 70), text, font=font_big, fill=(222, 231, 255))
sub = "~ postcard from a very small winter ~"
sb = d.textbbox((0, 0), sub, font=font_small)
d.text((W//2 - (sb[2]-sb[0])//2, 145), sub, font=font_small, fill=(160, 175, 220))

img = img.convert("RGB")
img.save(".scratch/winter_postcard.png")
print("saved .scratch/winter_postcard.png", img.size)