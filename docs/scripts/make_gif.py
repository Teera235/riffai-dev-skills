"""Render docs/images/demo.gif: a compressed replay of a real riffai-dev run.

House style: Space Mono, thin lines, ink/white plus yellow (a human signs)
and red (a stop). Run: python make_demo.py <fonts_dir> <out.gif>
"""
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
SCEN, OUT = sys.argv[1], sys.argv[2]
import importlib.util as _u
_s = _u.spec_from_file_location("scen", SCEN); S = _u.module_from_spec(_s); _s.loader.exec_module(S)
W, H = 1000, 600
INK, WHITE, GREY = (34, 34, 34), (255, 255, 255), (154, 154, 154)
YEL, RED = (255, 243, 205), (217, 56, 30)

reg = lambda s: ImageFont.truetype(f"{FONTS}/SpaceMono-Regular.ttf", s)
bold = lambda s: ImageFont.truetype(f"{FONTS}/SpaceMono-Bold.ttf", s)
F_TERM, F_TERM_B = reg(16), bold(16)
F_BOX, F_SMALL, F_TITLE = bold(13), reg(12), bold(15)

STAGES, GATES, SCRIPT = S.STAGES, S.GATES, S.SCRIPT
STYLE = {
    "cmd": (INK, F_TERM_B, None), "head": (INK, F_TERM_B, None),
    "ok": (INK, F_TERM, None), "warn": (INK, F_TERM, None),
    "stop": (WHITE, F_TERM_B, RED), "gate": (INK, F_TERM_B, YEL),
    "dim": (GREY, F_TERM, None), "plain": (INK, F_TERM, None),
}

# layout
STRIP_Y, BOX_H = 62, 46
TERM = (30, 140, W - 30, H - 50)  # x0, y0, x1, y1
LH, PAD = 25, 18
MAX_LINES = (TERM[3] - TERM[1] - 2 * PAD - 22) // LH


def pipeline(d, active, mode):
    n, gap = len(STAGES), 14
    bw = (W - 60 - gap * (n - 1)) / n
    for i, name in enumerate(STAGES):
        x0 = 30 + i * (bw + gap)
        x1 = x0 + bw
        fill, fg, width = WHITE, INK, 1
        if i in GATES:
            fill = YEL
        if i == active:
            width = 3
            if mode == "stop":
                fill, fg = RED, WHITE
            elif i not in GATES:
                fill, fg = INK, WHITE
        d.rounded_rectangle([x0, STRIP_Y, x1, STRIP_Y + BOX_H], 6, fill=fill, outline=INK, width=width)
        tw = d.textlength(name, font=F_BOX)
        d.text((x0 + (bw - tw) / 2, STRIP_Y + 14), name, font=F_BOX, fill=fg)
        if i < n - 1:
            ax = x1 + 2
            d.line([ax, STRIP_Y + BOX_H / 2, ax + gap - 4, STRIP_Y + BOX_H / 2], fill=INK, width=1)
            d.polygon([(ax + gap - 4, STRIP_Y + BOX_H / 2 - 3), (ax + gap - 1, STRIP_Y + BOX_H / 2),
                       (ax + gap - 4, STRIP_Y + BOX_H / 2 + 3)], fill=INK)


def frame(lines, partial, active, mode, cursor):
    im = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(im)
    d.text((30, 20), "riffai-dev", font=F_TITLE, fill=INK)
    d.text((30 + d.textlength("riffai-dev  ", font=F_TITLE), 22),
           S.SUBTITLE,
           font=F_SMALL, fill=GREY)
    pipeline(d, active, mode)
    x0, y0, x1, y1 = TERM
    d.rectangle([x0, y0, x1, y1], outline=INK, width=1)
    d.line([x0, y0 + 22, x1, y0 + 22], fill=INK, width=1)
    for k in range(3):
        d.ellipse([x0 + 10 + k * 14, y0 + 7, x0 + 18 + k * 14, y0 + 15], outline=INK, width=1)
    d.text((x0 + 60, y0 + 3), S.TERM_TITLE, font=F_SMALL, fill=GREY)
    shown = lines + ([partial] if partial else [])
    shown = shown[-MAX_LINES:]
    y = y0 + 22 + PAD
    for txt, style in shown:
        fg, font, bg = STYLE[style]
        if bg:
            tw = d.textlength(txt, font=font)
            d.rectangle([x0 + PAD - 6, y - 2, x0 + PAD + tw + 8, y + LH - 4], fill=bg)
        d.text((x0 + PAD, y), txt, font=font, fill=fg)
        last_end = x0 + PAD + d.textlength(txt, font=font)
        last_y = y
        y += LH
    if cursor and shown:
        d.rectangle([last_end + 4, last_y + 3, last_end + 13, last_y + 20], fill=INK)
    d.text((30, H - 36), S.FOOTER,
           font=F_SMALL, fill=INK)
    return im


frames, durs = [], []
done = []
CH, STEP_MS = 7, 28
for stage, text, style, hold in SCRIPT:
    mode = "stop" if style == "stop" else ""
    active = stage if stage is not None else -1
    for n in range(CH, len(text) + CH, CH):
        frames.append(frame(done, (text[:n], style), active, mode, True))
        durs.append(STEP_MS)
    done.append((text, style))
    if hold:
        # blink the cursor while holding
        t = 0
        while t < hold:
            on = (t // 400) % 2 == 0
            frames.append(frame(done, None, active, mode, on))
            durs.append(min(400, hold - t))
            t += 400
    else:
        frames.append(frame(done, None, active, mode, True))
        durs.append(120)

pal = Image.new("P", (1, 1))
pal.putpalette(list(INK + WHITE + GREY + YEL + RED) + [0] * (256 - 5) * 3)
q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
q[0].save(OUT, save_all=True, append_images=q[1:], duration=durs, loop=0, optimize=True, disposal=1)
print(len(frames), "frames", sum(durs) / 1000, "s")
