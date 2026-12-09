"""
heartbeat.py - a small romantic ASCII animation.

A heart drawn from an implicit equation, pulsing like a real heartbeat,
shimmering in pink, with tiny hearts drifting upward and a message that
fades in underneath.

    python heartbeat.py
    python heartbeat.py "for you"

Ctrl+C to stop. Needs a truecolor terminal (Windows Terminal, iTerm2,
GNOME Terminal, kitty, alacritty...).
"""

import math
import random
import shutil
import sys
import time

ESC = "\033["
RESET = ESC + "0m"
HOME = ESC + "H"
HIDE_CURSOR = ESC + "?25l"
SHOW_CURSOR = ESC + "?25h"

RAMP = " .:-=+*#%@"
HEART_RADIUS = 1.35


def fg(r, g, b):
    return f"{ESC}38;2;{r};{g};{b}m"


def heart_field(x, y):
    """Implicit heart: <= 0 inside, small positives just outside."""
    return (x * x + y * y - 1) ** 3 - x * x * y ** 3


def heartbeat(t):
    """A quick double thump, then a rest — once per cycle."""
    phase = (t * 0.85) % 1.0
    first = math.exp(-((phase - 0.10) / 0.045) ** 2)
    second = 0.7 * math.exp(-((phase - 0.26) / 0.05) ** 2)
    return 1.0 + 0.11 * (first + second)


class Particle:
    """A little heart drifting up through the scene."""

    CHARS = ["\u2665", "\u2661", "*", ".", "+"]

    def __init__(self, cols, rows):
        self.reset(cols, rows, spawn_anywhere=True)

    def reset(self, cols, rows, spawn_anywhere=False):
        self.col = random.uniform(2, cols - 3)
        self.row = random.uniform(0, rows) if spawn_anywhere else rows + 1
        self.speed = random.uniform(0.35, 1.1)
        self.drift = random.uniform(-0.4, 0.4)
        self.char = random.choice(self.CHARS)
        self.life = random.uniform(6, 14)
        self.age = 0.0
        self.warmth = random.uniform(0.0, 1.0)

    def update(self, dt, cols, rows):
        self.age += dt
        self.row -= self.speed * dt
        self.col += self.drift * dt
        if self.age > self.life or self.row < -1 or not (0 <= self.col < cols):
            self.reset(cols, rows)

    def color(self):
        fade = max(0.0, 1.0 - self.age / self.life)
        return (int((225 + 30 * self.warmth) * fade),
                int(85 * fade),
                int((140 + 70 * self.warmth) * fade))


def scene_size():
    size = shutil.get_terminal_size(fallback=(80, 24))
    cols = max(20, min(size.columns - 1, 100))
    rows = max(12, min(size.lines - 2, 44))
    return cols, rows


def build_frame(t, cols, rows, particles, message, msg_age):
    grid = [[" "] * cols for _ in range(rows)]
    color = [[(0, 0, 0)] * cols for _ in range(rows)]
    pulse = heartbeat(t)

    for r in range(rows):
        y = (1 - 2 * r / (rows - 1)) * HEART_RADIUS
        for c in range(cols):
            x = (2 * c / (cols - 1) - 1) * HEART_RADIUS
            f = heart_field(x / pulse, y / pulse)

            if f <= 0:
                d = min(1.0, math.hypot(x, y) / HEART_RADIUS)
                shimmer = 0.55 + 0.45 * math.sin(t * 3.1 - d * 8.0)
                shade = 2 + int(shimmer * (len(RAMP) - 3))
                grid[r][c] = RAMP[shade]
                k = 1.0 - 0.55 * d
                color[r][c] = (int(255 * k * (0.85 + 0.15 * shimmer)),
                               int(60 * k * shimmer),
                               int(120 * k + 60 * shimmer))
            elif f < 0.18:
                g = 0.4 * (1 - f / 0.18)
                grid[r][c] = "."
                color[r][c] = (int(110 * g), int(15 * g), int(65 * g))

    for p in particles:
        c, r = int(p.col), int(p.row)
        if 0 <= r < rows and 0 <= c < cols:
            pr, pg, pb = p.color()
            if pr + pg + pb > 25:
                grid[r][c] = p.char
                color[r][c] = (pr, pg, pb)

    if message and msg_age > 0:
        alpha = min(1.0, msg_age / 1.6) * (0.75 + 0.25 * math.sin(t * 2.0))
        row = rows - 1
        start = (cols - len(message)) // 2
        for i, ch in enumerate(message):
            c = start + i
            if 0 <= c < cols:
                grid[row][c] = ch
                color[row][c] = (int(255 * alpha), int(120 * alpha), int(180 * alpha))

    lines = []
    for r in range(rows):
        buf, last = [], None
        for c in range(cols):
            col = color[r][c]
            if col != last:
                buf.append(fg(*col))
                last = col
            buf.append(grid[r][c])
        buf.append(RESET)
        lines.append("".join(buf))
    return "\n".join(lines)


def main():
    message = sys.argv[1] if len(sys.argv) > 1 else "for you"
    frame_time = 1.0 / 30.0

    cols, rows = scene_size()
    particles = [Particle(cols, rows) for _ in range(14)]

    sys.stdout.write(HIDE_CURSOR + ESC + "2J")
    sys.stdout.flush()

    t0 = last = time.perf_counter()
    try:
        while True:
            now = time.perf_counter()
            dt = min(0.1, now - last)
            last = now
            t = now - t0

            cols, rows = scene_size()
            for p in particles:
                p.update(dt, cols, rows)

            frame = build_frame(t, cols, rows, particles, message,
                                max(0.0, t - 2.5))
            sys.stdout.write(HOME + frame + ESC + "0J")
            sys.stdout.flush()

            pause = frame_time - (time.perf_counter() - now)
            if pause > 0:
                time.sleep(pause)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(SHOW_CURSOR + RESET + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()