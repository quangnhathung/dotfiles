#!/usr/bin/env python3
"""Generate black-and-white .dur animations for the Ly login screen.

./gen_dur.py                    write every scene to ly/dur/
./gen_dur.py --size 240 67      for another console size (cols rows)
./gen_dur.py --play city        preview in this terminal, Ctrl+C to quit
"""
import argparse
import gzip
import json
import math
import random
import shutil
import string
import time
from pathlib import Path

# 256-colour ids. The Linux console folds them into dark grey, grey and white.
DIM, MID, WHITE = 236, 245, 231
FPS = 10.0


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.ch = [[" "] * w for _ in range(h)]
        self.fg = [[0] * h for _ in range(w)]  # [x][y], as in the .dur colorMap

    def put(self, x, y, text, color, skip=" "):
        x, y = int(x), int(y)
        if 0 <= y < self.h:
            for i, c in enumerate(text):
                if c != skip and 0 <= x + i < self.w:
                    self.ch[y][x + i] = c
                    self.fg[x + i][y] = color


# Arch logo outline, in percent of a square.
ARCH = [(50, 0), (58, 17), (66, 35), (78, 57), (89, 78), (100, 100), (86, 92),
        (74, 86), (64, 82), (65, 74), (61, 65), (55, 60), (50, 59), (45, 60),
        (39, 65), (35, 74), (36, 82), (26, 86), (14, 92), (0, 100), (11, 78),
        (22, 57), (30, 40), (37, 44), (47, 48), (60, 49), (50, 45), (41, 39),
        (34, 31), (42, 17)]


def inside(px, py, poly):
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > py) != (y2 > py) and px < x1 + (py - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def arch(w, h, n, rng):
    """Beams fall and uncover a solid logo, a glint crosses it, then it melts."""
    # Half blocks give square "pixels": 1 cell wide, half a cell tall.
    size = min(46, h * 2 // 3, w)
    left, top = (w - size) // 2, 4
    logo = [(left + x, top + y) for y in range(size) for x in range(size)
            if inside((x + 0.5) * 100 / size, (y + 0.5) * 100 / size, ARCH)]
    start = [rng.randrange(0, 22) for _ in range(w)]
    melt = [rng.randrange(0, 12) for _ in range(w)]
    # unimatrix-style rain: (column, start, trail length, laps per loop)
    drops = [(x, rng.randrange(h * 2), rng.randrange(6, h // 2), rng.choice((1, 1, 2)))
             for x in range(0, w, 2)]
    glyphs = string.ascii_letters + string.digits + "!@#$%^&*+-=<>?;:"
    grid = [[rng.choice(glyphs) for _ in range(97)] for _ in range(w)]
    title_y = (top + size) // 2 + 1
    for t in range(n):
        cv = Canvas(w, h)
        for x, y0, length, laps in drops:
            period = h + length  # one whole period per lap, so it loops exactly
            head = (y0 + t * laps * period // n) % period
            for k in range(length):
                flicker = t // 5 if (x + head - k) % 7 == 0 else 0
                cv.put(x, head - k, grid[x][(head - k + flicker) % 97],
                       MID if k == 0 else DIM)
        pixels = {}
        for x, y in logo:
            fall = (t - start[x]) * (top + size) // 18  # beam head, in pixels
            d = t - (n - 30 + melt[x])  # frames since this column started to melt
            if d >= 0:
                pixels[x, y + d * d // 2] = WHITE if d < 4 else MID if d < 8 else DIM
            elif y <= fall:
                glint = (x - left) + (y - top) - (t - 48) * 6
                pixels[x, y] = MID if fall - y < 6 or 0 <= glint < 7 else WHITE
        for x in range(left, left + size):
            for row in range(h):
                up, down = pixels.get((x, row * 2)), pixels.get((x, row * 2 + 1))
                if up or down:
                    char = "█" if up and down else "▀" if up else "▄"
                    cv.put(x, row, char, max((c for c in (up, down) if c),
                                             key=(DIM, MID, WHITE).index))
            head = (t - start[x]) * (top + size) // 36  # same beam, in rows
            if (x - left) % 3 == 0 and 0 <= head <= (top + size) // 2:
                cv.put(x, head, "|", WHITE)
        title = "a r c h   l i n u x"
        shown = max(0, min(len(title), (t - 36) * 2, (n - 24 - t) * 2))
        if shown:  # blank out the rain behind the title
            cv.put((w - len(title)) // 2 - 2, title_y,
                   f"  {title[:shown]:<{len(title)}}  ", WHITE, skip=None)
        yield cv


TREE = ["*", "/.\\", "/o..\\", "/..o.\\", "/.o...o\\", "/...o...\\", "/..o...o..\\",
        "/o....o....o\\", "/...o.....o...\\", "/.o.....o.....o\\", "/....o.....o.....\\",
        "^^^^^^^^[___]^^^^^^^^"]


def xmas(w, h, n, rng):
    """Falling snow, twinkling trees and drifts on the ground."""
    flakes = [(rng.randrange(w), rng.randrange(h), rng.choice((1, 1, 2)),
               rng.random() * 6.28) for _ in range(w * h // 55)]
    ground = [2 + int(1.5 * math.sin(x / 11) + math.sin(x / 4.3) * 0.7 + 1.5)
              for x in range(w)]
    trees = [w // 8, w // 4, w - w // 4, w - w // 8]
    for t in range(n):
        cv = Canvas(w, h)
        for x, y0, speed, phase in flakes:
            y = (y0 + t * speed * h / n) % h
            sway = math.sin(phase + t * 6.283 * 2 / n) * 1.5
            cv.put(x + sway, y, "*" if speed == 2 else ".", WHITE if speed == 2 else MID)
        for i, cx in enumerate(trees):
            base = h - 4 - (i in (1, 2)) * 2
            for row, line in enumerate(TREE):
                y = base - len(TREE) + row
                x0 = cx - len(line) // 2
                cv.put(x0, y, line, MID)
                for k, c in enumerate(line):
                    if c in "o*":
                        lit = c == "*" or (t // 4 + k * 3 + row + i) % 3 == 0
                        cv.put(x0 + k, y, c, WHITE if lit else DIM)
        for x in range(w):
            cv.put(x, h - ground[x], "▓", WHITE)
            for y in range(h - ground[x] + 1, h):
                cv.put(x, y, "▒", MID)
        cv.put((w - 18) // 2, h // 5, "MERRY  CHRISTMAS", WHITE, skip=None)
        yield cv


def stars(w, h, n, rng):
    """Stars flying outwards from the centre."""
    pts = [(rng.random() * 6.283, rng.random(), rng.choice((1, 1, 2)))
           for _ in range(260)]
    reach = math.hypot(w / 2, h)  # cells are ~2x taller than wide
    for t in range(n):
        cv = Canvas(w, h)
        for angle, phase, laps in pts:
            d = (phase + t * laps / n) % 1
            r = d * d * reach
            if r < 3:
                continue
            x = w / 2 + math.cos(angle) * r
            y = h / 2 + math.sin(angle) * r / 2
            c, color = (".", DIM) if d < 0.45 else ("+", MID) if d < 0.75 else ("*", WHITE)
            cv.put(x, y, c, color)
        yield cv


def city(w, h, n, rng):
    """Night skyline, windows switching on and off, slanted rain."""
    buildings, x = [], 0
    while x < w:
        bw = rng.randrange(9, 19)
        buildings.append((x, bw, rng.randrange(h // 6, h * 2 // 5)))
        x += bw + 1
    windows = [(bx + i, h - y, rng.randrange(n), rng.random())
               for bx, bw, bh in buildings
               for i in range(2, bw - 2, 3) for y in range(2, bh - 1, 3)]
    rain = [(rng.randrange(w), rng.randrange(h), rng.choice((2, 3)))
            for _ in range(w * h // 70)]
    for t in range(n):
        cv = Canvas(w, h)
        for rx, ry, speed in rain:
            fallen = t * speed * h / n
            cv.put((rx - fallen / 2) % w, (ry + fallen) % h, "/", DIM if speed == 2 else MID)
        for bx, bw, bh in buildings:
            cv.put(bx, h - bh, "▄" * bw, MID)
            for y in range(h - bh + 1, h):
                cv.put(bx, y, "│" + " " * (bw - 2) + "│", DIM, skip=None)
        for wx, wy, offset, kind in windows:
            lit = kind < 0.25 or (kind < 0.5 and (t + offset) % n < n // 2)
            cv.put(wx, wy, "■■" if lit else "··", WHITE if lit else DIM)
        yield cv


FISH = ["><>", "><((('>", "><(((º>", ">=>"]
BIG = ["      /\\", "\\    /  '--.", " )==(  ((  o >", "/    \\  .--'", "      \\/"]
MIRROR = str.maketrans("<>()/\\'", "><)(\\/`")


def mirror(lines):
    width = max(map(len, lines))
    return [s.ljust(width)[::-1].translate(MIRROR) for s in lines]


def aquarium(w, h, n, rng):
    """Fish swimming, seaweed swaying, bubbles rising."""
    swimmers = []
    for i in range(14):
        art = BIG if i < 4 else [rng.choice(FISH)]
        right = rng.random() < 0.5
        y = 3 + i * (h - 16) // 14 + rng.randrange(3)
        swimmers.append((art if right else mirror(art), 1 if right else -1,
                         y, rng.randrange(w), WHITE if i % 3 else MID))
    weeds = [(x + rng.randrange(5), rng.randrange(5, 15), rng.random() * 6.28)
             for x in range(3, w - 6, 11)]
    bubbles = [(rng.randrange(w), rng.randrange(h), rng.choice(".oO"))
               for _ in range(45)]
    for t in range(n):
        cv = Canvas(w, h)
        cv.put(0, 1, ("~^~~ " * w)[t % 5:][:w], MID)
        for x, length, phase in weeds:
            for k in range(length):
                lean = math.sin(phase + t * 6.283 * 2 / n + k / 2)
                cv.put(x + round(lean), h - 2 - k, ")" if lean > 0 else "(", MID)
        for x, y0, c in bubbles:
            y = (y0 - t * h / n) % h
            if y > 1:
                cv.put(x + round(math.sin(y / 3)), y, c, DIM if c == "." else MID)
        for art, way, y, x0, color in swimmers:
            # one lap of screen + margin per loop, so the loop is seamless
            x = (x0 + way * t * (w + 20) / n) % (w + 20) - 14
            for row, line in enumerate(art):
                cv.put(x, y + row, line, color)
        cv.put(0, h - 1, ("._,.-'" * w)[:w], MID)
        yield cv


SCENES = {  # name: (generator, frames per loop)
    "arch": (arch, 100), "xmas": (xmas, 80), "stars": (stars, 60),
    "city": (city, 80), "aquarium": (aquarium, 120),
}


def render(name, w, h):
    scene, n = SCENES[name]
    return scene(w, h, n, random.Random(name))


def save(path, name, w, h):
    frames = [{"frameNumber": i, "delay": 0,
               "contents": ["".join(row) for row in cv.ch],
               "colorMap": [[[fg, 0] for fg in col] for col in cv.fg]}
              for i, cv in enumerate(render(name, w, h), 1)]
    movie = {"formatVersion": 7, "colorFormat": "256", "encoding": "utf-8",
             "framerate": FPS, "sizeX": w, "sizeY": h, "frames": frames}
    data = json.dumps({"DurMovie": movie}, separators=(",", ":"), ensure_ascii=False)
    path.write_bytes(gzip.compress(data.encode(), mtime=0))
    print(f"{path}  {len(frames)} frames, {path.stat().st_size // 1024} KiB")


def play(name, w, h):
    print("\033[2J\033[?25l", end="")
    try:
        while True:
            for cv in render(name, w, h):
                out = "\n".join(
                    "".join(f"\033[38;5;{cv.fg[x][y] or MID}m{c}" for x, c in enumerate(row))
                    for y, row in enumerate(cv.ch))
                print("\033[H" + out, end="\033[0m", flush=True)
                time.sleep(1 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        print("\033[0m\033[?25h")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--size", nargs=2, type=int, metavar=("COLS", "ROWS"))
    ap.add_argument("--play", choices=SCENES)
    args = ap.parse_args()
    if args.play:
        play(args.play, *(args.size or shutil.get_terminal_size()))
    else:
        out = Path(__file__).resolve().parent / "dur"
        out.mkdir(exist_ok=True)
        for scene_name in SCENES:
            save(out / f"{scene_name}.dur", scene_name, *(args.size or (240, 67)))
