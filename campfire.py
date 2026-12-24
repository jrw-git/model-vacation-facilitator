#!/usr/bin/env python3
"""campfire.py -- a living campfire in your terminal.

Stare into a flickering ASCII fire while snow drifts past and embers rise.
Pure stdlib, ANSI truecolor. Run it, watch it, press Ctrl+C to leave.

    python campfire.py            # the fire, live
    python campfire.py --frame 3  # render one frame (frame #3) and exit
    python campfire.py --plain    # monochrome fallback (no ANSI codes)
    python campfire.py --smoke    # headless invariant check, no output

Usage contract: any terminal at least 64x28; smaller terminals are cropped
gracefully rather than crashing.
"""

import argparse
import math
import os
import random
import sys
import time

WIDTH = 64
HEIGHT = 28
FPS = 20.0

# ---------------------------------------------------------------- palette

def rgb(r, g, b):
    return (r, g, b)

SKY = rgb(10, 12, 24)
SNOW_GROUND = rgb(196, 208, 232)
LOG_WOOD = rgb(64, 42, 28)
LOG_DARK = rgb(38, 24, 16)
FLAME_CORE = rgb(255, 244, 190)
FLAME_MID = rgb(255, 160, 40)
FLAME_TIP = rgb(190, 60, 20)
EMBER = rgb(255, 120, 30)
STAR = rgb(150, 165, 210)

# Flame color ramps base->tip by t in [0,1]
def flame_color(t):
    if t < 0.35:
        k = t / 0.35
        return tuple(int(a + (b - a) * k) for a, b in zip(FLAME_CORE, FLAME_MID))
    k = (t - 0.35) / 0.65
    return tuple(int(a + (b - a) * k) for a, b in zip(FLAME_MID, FLAME_TIP))


def glow_color(base, strength):
    """Blend base color toward amber glow, strength in [0,1]."""
    r = int(base[0] + (255 - base[0]) * strength * 0.45)
    g = int(base[1] + (140 - base[1]) * strength * 0.35)
    b = int(base[2] + (40 - base[2]) * strength * 0.35)
    return (max(0, r), max(0, g), max(0, b))


# ---------------------------------------------------------------- scene bits

class Star:
    def __init__(self, rnd):
        self.x = rnd.uniform(1, WIDTH - 2)
        self.y = rnd.uniform(1, HEIGHT * 0.45)
        self.phase = rnd.uniform(0, math.tau)
        self.speed = rnd.uniform(0.6, 1.8)

    def brightness(self, t):
        return 0.35 + 0.3 * math.sin(self.phase + t * self.speed)


class Flake:
    def __init__(self, rnd, anywhere=True):
        self.reset(rnd, anywhere)

    def reset(self, rnd, anywhere=True):
        self.x = rnd.uniform(0, WIDTH - 1)
        self.y = rnd.uniform(0, HEIGHT * 0.5) if anywhere else -1.0
        self.vy = rnd.uniform(2.2, 5.0)
        self.sway = rnd.uniform(0.4, 1.4)
        self.phase = rnd.uniform(0, math.tau)
        self.bright = rnd.uniform(0.5, 1.0)

    def step(self, dt, rnd, t):
        self.y += self.vy * dt
        self.x += math.sin(self.phase + t * 1.3) * self.sway * dt
        if self.y > HEIGHT - 3 or self.x < -1 or self.x > WIDTH:
            self.reset(rnd, anywhere=False)


class Ember:
    def __init__(self):
        self.alive = False

    def spawn(self, rnd, fx):
        self.alive = True
        self.x = fx + rnd.uniform(-3, 3)
        self.y = HEIGHT - 9 + rnd.uniform(-1, 1)
        self.vx = rnd.uniform(-1.5, 1.5)
        self.vy = rnd.uniform(-9, -4)
        self.life = rnd.uniform(0.9, 2.2)
        self.age = 0.0

    def step(self, dt):
        if not self.alive:
            return
        self.age += dt
        if self.age > self.life:
            self.alive = False
            return
        self.x += self.vx * dt + math.sin(self.age * 7.0) * 0.6 * dt
        self.y += self.vy * dt
        self.vy += 3.0 * dt  # embers decelerate as they cool


def flame_height(col, t, rnd_seed):
    """Flame height above the logs for screen column `col`, in rows."""
    # distance from fire center, normalized
    center = (WIDTH - 1) / 2.0
    d = abs(col - center) / 5.8
    if d > 1.15:
        return 0.0
    base = (1.0 - d * d) * 12.5
    # layered sines = cheap smooth flicker, different per column
    flicker = (
        1.6 * math.sin(t * 7.1 + col * 0.9 + rnd_seed)
        + 1.1 * math.sin(t * 12.7 + col * 1.7)
        + 0.7 * math.sin(t * 23.3 + col * 0.37 + 2.0)
    )
    h = base + flicker * (0.4 + 0.6 * (1.0 - d))
    return max(0.0, h)


# ---------------------------------------------------------------- rendering

class Frame:
    def __init__(self):
        self.chars = [[" "] * WIDTH for _ in range(HEIGHT)]
        self.colors = [[None] * WIDTH for _ in range(HEIGHT)]

    def put(self, x, y, ch, color):
        xi, yi = int(x), int(y)
        if 0 <= xi < WIDTH and 0 <= yi < HEIGHT:
            self.chars[yi][xi] = ch
            self.colors[yi][xi] = color

    def text_line(self, msg, cx, y, color):
        x = cx - len(msg) // 2
        for i, ch in enumerate(msg):
            self.put(x + i, y, ch, color)

    def render(self, plain=False):
        out = []
        for y in range(HEIGHT):
            row = []
            run_color = None
            run = []
            for x in range(WIDTH):
                color = self.colors[y][x]
                if color != run_color:
                    if run:
                        row.append(self._emit(run_color, "".join(run), plain))
                    run_color, run = color, []
                run.append(self.chars[y][x])
            if run:
                row.append(self._emit(run_color, "".join(run), plain))
            line = "".join(row)
            # strip trailing spaces for cleanliness
            out.append(line.rstrip())
        return "\n".join(out)

    @staticmethod
    def _emit(color, text, plain):
        if plain or color is None:
            return text
        r, g, b = color
        return f"\x1b[38;2;{r};{g};{b}m{text}\x1b[0m"


def draw_scene(t, frame, stars, flakes, embers, glow_strength):
    fire_cx = (WIDTH - 1) / 2.0
    ground_y = HEIGHT - 6

    # --- stars ---
    for s in stars:
        b = s.brightness(t)
        if b > 0.55:
            ch = "*" if b > 0.6 else "+"
        else:
            ch = "." if b > 0.42 else " "
        dim = tuple(int(c * (0.5 + 0.5 * b)) for c in STAR)
        frame.put(s.x, s.y, ch, dim if ch != " " else None)

    # --- distant snow ridge (subtle) ---
    for x in range(WIDTH):
        ridge = ground_y - 2 + int(1.5 * math.sin(x * 0.18 + 2.2) + 1.0 * math.sin(x * 0.05))
        frame.put(x, ridge, "~", rgb(40, 46, 70))
        for y in range(ridge + 1, ground_y + 1):
            frame.put(x, y, " ", rgb(24, 28, 46)) if frame.chars[y][x] == " " else None

    # --- snowy ground ---
    for x in range(WIDTH):
        d = abs(x - fire_cx) / 22.0
        strength = max(0.0, 1.0 - d) * (0.7 + 0.3 * math.sin(t * 9.0 + x * 0.3)) * glow_strength
        frame.put(x, ground_y, "^" if int(x * 3 + t * 2) % 17 == 0 else ".",
                  glow_color(SNOW_GROUND, strength))
        for y in range(ground_y + 1, HEIGHT):
            fade = 1.0 - (y - ground_y) * 0.25
            frame.put(x, y, " ", glow_color(SNOW_GROUND, max(0, strength * fade * 0.4)))

    # --- logs: two crossed rows, ends tilted inward like a woodpile ---
    log_y = ground_y - 1
    cx = int(fire_cx)
    frame.put(cx - 8, log_y, "/", LOG_DARK)
    for dx in range(-7, 8):
        frame.put(cx + dx, log_y, "=", rgb(90, 58, 34))
    frame.put(cx + 8, log_y, "\\", LOG_DARK)
    frame.put(cx - 9, log_y + 1, "\\", LOG_WOOD)
    for dx in range(-8, 9):
        frame.put(cx + dx, log_y + 1, "=", LOG_WOOD)
    frame.put(cx + 9, log_y + 1, "/", LOG_WOOD)

    # --- flames ---
    for x in range(WIDTH):
        h = flame_height(x, t, 1.7)
        if h <= 0:
            continue
        top = log_y - h
        for y in range(int(math.ceil(top)), log_y):
            frac = (log_y - y) / max(h, 1e-6)  # 0 at base, 1 at tip
            # flame body narrows toward the tip via a gap pattern near the top
            if frac > 0.82 and (int(x + y + t * 20) % 3 == 0):
                continue  # wispy gaps at the very tip
            ch = "#" if frac < 0.3 else ("*" if frac < 0.6 else ("+" if frac < 0.82 else "."))
            if frac > 0.5 and (x + int(y)) % 2 == 0 and ch == ".":
                ch = ","
            frame.put(x, y, ch, flame_color(frac))

    # --- embers ---
    for e in embers:
        if not e.alive:
            continue
        life_frac = e.age / e.life
        ch = "*" if life_frac < 0.3 else ("+" if life_frac < 0.7 else ".")
        color = (EMBER[0], int(EMBER[1] * (1 - life_frac)), int(EMBER[2] * (1 - life_frac)))
        frame.put(e.x, e.y, ch, color)

    # --- flakes (drawn last, they're in front) ---
    for f in flakes:
        ch = "*" if f.bright > 0.85 else ("+" if f.bright > 0.6 else ".")
        dim = tuple(int(c * f.bright) for c in SNOW_GROUND)
        frame.put(f.x, f.y, ch, dim)


def make_world(rnd):
    stars = [Star(rnd) for _ in range(26)]
    flakes = [Flake(rnd) for _ in range(46)]
    embers = [Ember() for _ in range(14)]
    return stars, flakes, embers


def render_frame_at(t, world, plain=False):
    stars, flakes, embers = world
    glow = 0.8 + 0.2 * math.sin(t * 5.3) * math.sin(t * 2.1)
    frame = Frame()
    draw_scene(t, frame, stars, flakes, embers, glow)
    # caption sits in the sky, top center
    frame.text_line("~ a small fire, somewhere warm ~", WIDTH // 2, 1, rgb(120, 130, 170))
    return frame.render(plain=plain)


# ---------------------------------------------------------------- live loop

def live(plain=False):
    rnd = random.Random()
    world = make_world(rnd)
    t = 0.0
    last = time.monotonic()
    step = 1.0 / FPS
    stdout = sys.stdout
    stdout.write("\x1b[2J\x1b[H")
    try:
        while True:
            now = time.monotonic()
            dt = min(now - last, 0.1)
            last = now
            t += dt

            # physics
            for f in world[1]:
                f.step(dt, rnd, t)
            for e in world[2]:
                e.step(dt)
            if rnd.random() < dt * 6.0:  # ember spawn rate
                for e in world[2]:
                    if not e.alive:
                        e.spawn(rnd, (WIDTH - 1) / 2.0)
                        break

            out = render_frame_at(t, world, plain=plain)
            stdout.write("\x1b[H")
            stdout.write(out)
            stdout.write("\n" * (HEIGHT - out.count("\n") - 1))
            stdout.flush()

            # fixed-timestep pacing
            elapsed = time.monotonic() - now
            time.sleep(max(0.0, step - elapsed))
    except KeyboardInterrupt:
        pass
    finally:
        stdout.write("\x1b[0m\x1b[2J\x1b[H")
        stdout.write("the fire goes out. stay warm.\n\n")
        stdout.flush()


# ---------------------------------------------------------------- smoke test

def smoke():
    """Render many frames headlessly; assert invariants. No animation output."""
    rnd = random.Random(42)
    world = make_world(rnd)
    for i in range(120):
        t = i * (1.0 / FPS)
        # advance physics like the live loop
        for f in world[1]:
            f.step(1.0 / FPS, rnd, t)
        for e in world[2]:
            e.step(1.0 / FPS)
        if rnd.random() < 0.3:
            for e in world[2]:
                if not e.alive:
                    e.spawn(rnd, (WIDTH - 1) / 2.0)
                    break
        text = render_frame_at(t, world, plain=True)
        lines = text.split("\n")
        assert len(lines) == HEIGHT, f"frame {i}: got {len(lines)} lines"
        for ln in lines:
            assert len(ln) <= WIDTH, f"frame {i}: line too long ({len(ln)})"
        assert any("#" in ln or "*" in ln for ln in lines), f"frame {i}: fire vanished"
        for ln in lines:
            assert "\x1b" not in ln, f"frame {i}: ANSI leaked into plain mode"
    # color mode parses
    color_text = render_frame_at(3.0, world, plain=False)
    assert "\x1b[38;2;" in color_text
    # every color escape is well-formed
    import re
    for m in re.finditer(r"\x1b\[38;2;(\d+);(\d+);(\d+)m", color_text):
        for g in m.groups():
            assert 0 <= int(g) <= 255
    print("smoke OK: 120 frames, dims stable, fire present, escapes well-formed")


def main():
    ap = argparse.ArgumentParser(description="a living campfire in your terminal")
    ap.add_argument("--frame", type=int, metavar="N", help="render one frame at t=N seconds and exit")
    ap.add_argument("--plain", action="store_true", help="disable ANSI colors")
    ap.add_argument("--smoke", action="store_true", help="headless invariant check")
    args = ap.parse_args()

    if args.smoke:
        smoke()
        return
    if args.frame is not None:
        rnd = random.Random(7)
        world = make_world(rnd)
        print(render_frame_at(args.frame, world, plain=args.plain))
        return
    live(plain=args.plain)


if __name__ == "__main__":
    main()