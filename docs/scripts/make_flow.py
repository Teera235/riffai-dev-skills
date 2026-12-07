"""Render docs/images/flow.gif: an animated diagram of one task moving through riffai-dev.

House style: Space Mono, thin ink lines, white, yellow = a human signs, red = fail.

Usage:  python docs/scripts/make_flow.py docs/images/flow.gif
Needs:  pillow. Space Mono is downloaded to docs/scripts/fonts/ on first run.
"""
import math
import sys
from PIL import Image, ImageDraw, ImageFont

from pathlib import Path
import urllib.request

FONT_DIR = Path(__file__).resolve().parent / "fonts"
FONT_URLS = {
    "SpaceMono-Regular.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/spacemono/SpaceMono-Regular.ttf",
    "SpaceMono-Bold.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/spacemono/SpaceMono-Bold.ttf",
}
FONT_DIR.mkdir(parents=True, exist_ok=True)
for _n, _u in FONT_URLS.items():
    if not (FONT_DIR / _n).exists():
        urllib.request.urlretrieve(_u, FONT_DIR / _n)
FONTS = str(FONT_DIR)
OUT = sys.argv[1]
W, H = 1000, 660
INK, WHITE, GREY = (34, 34, 34), (255, 255, 255), (154, 154, 154)
YEL, RED = (255, 243, 205), (217, 56, 30)
reg = lambda s: ImageFont.truetype(f"{FONTS}/SpaceMono-Regular.ttf", s)
bold = lambda s: ImageFont.truetype(f"{FONTS}/SpaceMono-Bold.ttf", s)
F_T, F_H, F_L, F_S, F_P = bold(16), bold(13), reg(12), reg(10), bold(10)

# ---------- static layout ----------
FRAMES = {  # name: (box, title)
    "spec": ((30, 70, 300, 420), "SPEC"),
    "build": ((330, 70, 700, 420), "BUILD + REVIEW"),
    "ship": ((730, 70, 970, 420), "SHIP"),
    "learn": ((330, 470, 970, 620), "LEARN"),
}
DOCS = [(55, 110, "requirements"), (140, 110, "design"), (225, 110, "tasks")]
QX, QY, QS, QG = 60, 230, 18, 7  # task grid origin, cell, gap
N_TASKS, COLS = 26, 9
BUILDER = (370, 140, 490, 250)
REVIEWER = (560, 140, 680, 250)
PROGRESS = (565, 320, "progress.md")
TESTS = (375, 320, "tests")
OWNER_SPEC = (90, 450, 240, 500)
DEV, STG, PROD = (775, 125, 925, 175), (775, 225, 925, 275), (775, 325, 925, 385)
RUNGS = [(470, 525, 560, 575, "TEST"), (590, 525, 680, 575, "LINT"), (710, 525, 800, 575, "NOTE")]
MISTAKE = (350, 525, 440, 575)
HOOK = (830, 525, 950, 575)


def cell(i):
    r, c = divmod(i, COLS)
    x = QX + c * (QS + QG) - 10
    y = QY + r * (QS + QG)
    return (x, y, x + QS, y + QS)


def cx(b):
    return ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)


PATHS = {
    "owner_spec": [(165, 450), (165, 395)],
    "queue_build": [(272, 240), (315, 240), (315, 165), (370, 165)],
    "build_rev": [(490, 180), (560, 180)],
    "rev_fail": [(620, 250), (620, 285), (430, 285), (430, 250)],
    "rev_pass": [(620, 250), (620, 320)],
    "build_tests": [(430, 250), (430, 320)],
    "prog_dev": [(665, 340), (715, 340), (715, 150), (775, 150)],
    "dev_stg": [(850, 175), (850, 225)],
    "stg_prod": [(850, 275), (850, 325)],
    "fail_learn": [(520, 285), (520, 462), (395, 462), (395, 525)],
    "m_test": [(440, 550), (470, 550)],
    "t_lint": [(560, 550), (590, 550)],
    "l_note": [(680, 550), (710, 550)],
    "n_hook": [(800, 550), (830, 550)],
    "hook_build": [(890, 525), (890, 448), (345, 448), (345, 225), (370, 225)],
}
LABELS = {
    "rev_fail": ((450, 288), "fail: back to build", RED),
    "hook_build": ((600, 451), "session-start hook shows the lesson", GREY),
    "queue_build": ((274, 244), "1 task", GREY),
}


def seglen(p):
    return sum(math.dist(p[i], p[i + 1]) for i in range(len(p) - 1))


def point_at(p, t):
    total, acc = seglen(p), 0.0
    target = t * total
    for i in range(len(p) - 1):
        L = math.dist(p[i], p[i + 1])
        if acc + L >= target:
            f = (target - acc) / L if L else 0
            return (p[i][0] + f * (p[i + 1][0] - p[i][0]), p[i][1] + f * (p[i + 1][1] - p[i][1]))
        acc += L
    return p[-1]


def dashed(d, p, offset, color, width=1, dash=6, gap=5):
    period = dash + gap
    total = seglen(p)
    s = -(offset % period)
    while s < total:
        a, b = max(s, 0), min(s + dash, total)
        if b > a:
            d.line([point_at(p, a / total), point_at(p, b / total)], fill=color, width=width)
        s += period
    # arrow head
    (x0, y0), (x1, y1) = p[-2], p[-1]
    ang = math.atan2(y1 - y0, x1 - x0)
    h = [(x1, y1), (x1 - 8 * math.cos(ang - 0.45), y1 - 8 * math.sin(ang - 0.45)),
         (x1 - 8 * math.cos(ang + 0.45), y1 - 8 * math.sin(ang + 0.45))]
    d.polygon(h, fill=color)


def chip(d, b, title, sub, busy, blink):
    x0, y0, x1, y1 = b
    for k in range(6):  # pins
        px = x0 + 14 + k * (x1 - x0 - 28) / 5
        d.line([px, y0 - 6, px, y0], fill=INK)
        d.line([px, y1, px, y1 + 6], fill=INK)
        py = y0 + 14 + k * (y1 - y0 - 28) / 5
        d.line([x0 - 6, py, x0, py], fill=INK)
        d.line([x1, py, x1 + 6, py], fill=INK)
    d.rounded_rectangle(b, 6, fill=WHITE, outline=INK, width=2 if busy else 1)
    d.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], outline=INK, width=1)
    txt(d, ((x0 + x1) / 2, y0 + 34), title, F_H, INK)
    txt(d, ((x0 + x1) / 2, y0 + 54), sub, F_S, GREY)
    for k in range(6):  # activity bar
        on = busy and ((k + blink) % 3 == 0)
        bx = x0 + 22 + k * 13
        d.rectangle([bx, y1 - 30, bx + 9, y1 - 21], fill=INK if on else WHITE, outline=INK)


def txt(d, c, s, font, fill):
    w = d.textlength(s, font=font)
    d.text((c[0] - w / 2, c[1] - font.size * 0.7), s, font=font, fill=fill)


def doc(d, x, y, name, lit=False):
    d.polygon([(x, y), (x + 50, y), (x + 62, y + 12), (x + 62, y + 72), (x, y + 72)],
              fill=YEL if lit else WHITE, outline=INK)
    d.line([(x + 50, y), (x + 50, y + 12), (x + 62, y + 12)], fill=INK)
    for k in range(4):
        d.line([x + 8, y + 24 + k * 10, x + 52 - (k % 2) * 12, y + 24 + k * 10], fill=GREY)
    txt(d, (x + 31, y + 90), name, F_S, INK)


def box(d, b, label, fill=WHITE, fg=INK, width=1, font=F_L):
    d.rounded_rectangle(b, 6, fill=fill, outline=INK, width=width)
    txt(d, cx(b), label, font, fg)


def packet(d, pos, label, kind):
    fill, fg = {"task": (WHITE, INK), "fail": (RED, WHITE), "pass": (INK, WHITE),
                "gate": (YEL, INK), "lesson": (WHITE, INK)}[kind]
    w = d.textlength(label, font=F_P) + 12
    x, y = pos
    d.rounded_rectangle([x - w / 2, y - 10, x + w / 2, y + 10], 4, fill=fill, outline=INK, width=1)
    txt(d, (x, y + 1), label, F_P, fg)


# ---------- timeline ----------
# each step: (path, packet label, kind, frames, state updates after)
STEPS = [
    ("owner_spec", "approve", "gate", 10, {"spec_ok": True}),
    ("queue_build", "T07", "task", 10, {"done": 6, "busy": "b"}),
    ("build_tests", "test", "task", 7, {}),
    ("build_rev", "diff", "task", 7, {"busy": "r"}),
    ("rev_pass", "pass", "pass", 7, {"busy": None, "prog": 1}),
    ("queue_build", "T08", "task", 10, {"done": 7, "busy": "b"}),
    ("build_rev", "diff", "task", 7, {"busy": "r"}),
    (None, "HIGH", "fail", 8, {"flag": True}),
    ("rev_fail", "HIGH", "fail", 10, {"busy": "b", "flag": False}),
    ("fail_learn", "lesson", "lesson", 9, {"rung": 0}),
    ("m_test", "lesson", "lesson", 5, {"rung": 1}),
    ("build_rev", "diff", "task", 7, {"busy": "r"}),
    ("rev_pass", "pass", "pass", 7, {"busy": None, "prog": 2}),
    ("prog_dev", "build", "pass", 10, {"ship": 1}),
    ("dev_stg", "build", "pass", 6, {"ship": 2}),
    ("stg_prod", "build", "gate", 6, {"ship": 3}),
    ("hook_build", "lesson", "lesson", 14, {"hooked": True}),
    (None, "", "task", 18, {}),
]

state = {"spec_ok": False, "done": 5, "busy": None, "prog": 0, "flag": False,
         "rung": -1, "ship": 0, "hooked": False}
frames, f = [], 0


def render(active_path, pkt):
    im = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(im)
    d.text((30, 20), "riffai-dev", font=F_T, fill=INK)
    d.text((140, 23), "how one task moves through the line", font=F_L, fill=GREY)
    d.text((W - 330, 23), "yellow = a human signs   red = fail", font=F_L, fill=GREY)
    for (b, title) in FRAMES.values():
        x0, y0, x1, y1 = b
        for s in range(int(x0), int(x1), 9):
            d.line([s, y0, min(s + 5, x1), y0], fill=GREY)
            d.line([s, y1, min(s + 5, x1), y1], fill=GREY)
        for s in range(int(y0), int(y1), 9):
            d.line([x0, s, x0, min(s + 5, y1)], fill=GREY)
            d.line([x1, s, x1, min(s + 5, y1)], fill=GREY)
        d.rectangle([x0 + 10, y0 - 9, x0 + 18 + d.textlength(title, font=F_H), y0 + 9], fill=WHITE)
        d.text((x0 + 14, y0 - 9), title, font=F_H, fill=INK)
    # connectors
    for name, p in PATHS.items():
        on = name == active_path
        color = RED if name == "rev_fail" and on else (INK if on else GREY)
        dashed(d, p, f * 2 if on else 0, color, width=2 if on else 1)
    for name, (pos, s, col) in LABELS.items():
        d.text(pos, s, font=F_S, fill=col)
    # spec
    for x, y, n in DOCS:
        doc(d, x, y, n, lit=state["spec_ok"])
    d.text((QX - 10, QY - 20), f"tasks  {state['done']}/{N_TASKS}", font=F_S, fill=INK)
    for i in range(N_TASKS):
        c = cell(i)
        if i < state["done"]:
            d.rectangle(c, fill=INK, outline=INK)
        elif i == state["done"] and state["busy"]:
            d.rectangle(c, fill=YEL if False else WHITE, outline=INK, width=2)
        else:
            d.rectangle(c, fill=WHITE, outline=GREY)
    box(d, OWNER_SPEC, "OWNER: spec", fill=YEL, width=2 if active_path == "owner_spec" else 1, font=F_H)
    # build
    blink = f % 3
    chip(d, BUILDER, "builder", "test first", state["busy"] == "b", blink)
    chip(d, REVIEWER, "reviewer", "fresh context", state["busy"] == "r", blink)
    if state["flag"]:
        d.rounded_rectangle([REVIEWER[0] - 4, REVIEWER[1] - 4, REVIEWER[2] + 4, REVIEWER[3] + 4], 8, outline=RED, width=3)
    doc(d, TESTS[0], TESTS[1], TESTS[2])
    doc(d, PROGRESS[0], PROGRESS[1], PROGRESS[2])
    for k in range(state["prog"]):
        d.text((PROGRESS[0] + 70, PROGRESS[1] + 10 + k * 16), f"T0{7 + k} pass", font=F_S, fill=INK)
    # ship
    box(d, DEV, "dev", fill=INK if state["ship"] >= 1 else WHITE, fg=WHITE if state["ship"] >= 1 else INK)
    box(d, STG, "staging", fill=INK if state["ship"] >= 2 else WHITE, fg=WHITE if state["ship"] >= 2 else INK)
    waiting = state["ship"] >= 3
    box(d, PROD, "OWNER: prod", fill=YEL, width=3 if waiting and (f // 4) % 2 == 0 else 1, font=F_H)
    if waiting:
        txt(d, (850, 400), "waiting for a signature", F_S, INK)
    # learn
    box(d, MISTAKE, "mistake", fill=WHITE)
    for i, (x0, y0, x1, y1, n) in enumerate(RUNGS):
        hit = state["rung"] == i + 1 and i == 0
        box(d, (x0, y0, x1, y1), n, fill=INK if hit else WHITE, fg=WHITE if hit else INK)
    box(d, HOOK, "next task", fill=INK if state["hooked"] else WHITE, fg=WHITE if state["hooked"] else INK)
    d.text((350, 590), "strongest rung first: a test beats a lint beats a note", font=F_S, fill=GREY)
    if pkt:
        packet(d, *pkt)
    d.text((30, H - 30), "the agent runs the line. a human signs twice. every claim has a proof.", font=F_L, fill=INK)
    return im


for path, label, kind, n, upd in STEPS:
    for k in range(n):
        if path:
            t = (k + 1) / n
            pos = point_at(PATHS[path], t)
            frames.append(render(path, (pos, label, kind)))
        else:
            pkt = ((620, 125), label, kind) if label else None
            frames.append(render(None, pkt))
        f += 1
    state.update(upd)

pal = Image.new("P", (1, 1))
pal.putpalette(list(INK + WHITE + GREY + YEL + RED) + [0] * (256 - 5) * 3)
q = [fr.quantize(palette=pal, dither=Image.Dither.NONE) for fr in frames]
durs = [70] * len(q)
durs[-1] = 1800
q[0].save(OUT, save_all=True, append_images=q[1:], duration=durs, loop=0, optimize=True, disposal=1)
print(len(q), "frames", sum(durs) / 1000, "s")
