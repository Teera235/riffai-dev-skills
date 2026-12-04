"""Regenerate every figure in docs/images/.

Usage:  python docs/scripts/draw_figures.py
Needs:  matplotlib, pillow. Fonts (Humor Sans, Space Mono) are downloaded to docs/scripts/fonts/ on first run.

House style
- Explainer figures: xkcd hand-drawn, Humor Sans, 4 colours only (ink, white, light yellow, red).
  Yellow = a human decision. Red = the one thing not to miss (failure path, stop).
- Hero banner: monochrome, thin lines, Space Mono.
"""
from __future__ import annotations

import urllib.request
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.font_manager as fm  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "images"
FONTS = Path(__file__).resolve().parent / "fonts"
FONT_URLS = {
    "Humor-Sans.ttf": "https://raw.githubusercontent.com/shreyankg/xkcd-desktop/master/Humor-Sans.ttf",
    "SpaceMono-Regular.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/spacemono/SpaceMono-Regular.ttf",
    "SpaceMono-Bold.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/spacemono/SpaceMono-Bold.ttf",
}
INK, RED, YELLOW, GREY = "#222222", "#d9381e", "#fff3cd", "#9a9a9a"


def ensure_fonts() -> None:
    FONTS.mkdir(parents=True, exist_ok=True)
    for name, url in FONT_URLS.items():
        path = FONTS / name
        if not path.exists():
            urllib.request.urlretrieve(url, path)
        fm.fontManager.addfont(str(path))


def save(fig, name: str, colors: int = 24) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    fig.savefig(path, dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    Image.open(path).convert("RGB").quantize(colors=colors).save(path)
    print(f"wrote {path.relative_to(ROOT)}")


# ---------- xkcd helpers ----------
def xkcd_canvas(w: float, h: float):
    plt.xkcd(scale=1, length=100, randomness=2)
    plt.rcParams.update({"font.family": "Humor Sans", "font.size": 13, "path.effects": []})
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, kind="normal", size=12):
    fc, lw = {"normal": ("white", 1.6), "gate": (YELLOW, 2.4)}[kind]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.15",
                                fc=fc, ec=INK, lw=lw))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK)


def frame(ax, x, y, w, h, label=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.2",
                                fc="none", ec=INK, lw=1.1, ls="--"))
    if label:
        ax.text(x + 0.15, y + h - 0.32, label, fontsize=11, color=INK)


def arrow(ax, p, q, color=INK, label=None, label_dy=0.15, size=11):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=16, lw=1.6, color=color))
    if label:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + label_dy, label, ha="center",
                fontsize=size, color=color)


def poly(ax, pts, color=INK, head=True):
    for a, b in zip(pts[:-2], pts[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=1.6)
    if head:
        arrow(ax, pts[-2], pts[-1], color=color)
    else:
        ax.plot([pts[-2][0], pts[-1][0]], [pts[-2][1], pts[-1][1]], color=color, lw=1.6)


def insight(ax, x, y, text):
    ax.text(x, y, text, ha="center", fontsize=14, color=INK)


# ---------- figures ----------
def hero() -> None:
    fig, ax = xkcd_canvas(13, 4.6)
    ax.text(0.35, 3.75, "riffai-dev", fontsize=46, color=INK)
    ax.text(0.4, 3.15, "a spec-driven, review-gated software development system for AI coding agents",
            fontsize=14, color=INK)
    frame(ax, 0.2, 0.25, 12.6, 2.45, None)
    ax.text(12.65, 2.4, "the agent runs this", ha="right", fontsize=11, color=INK)
    stages = [("SPEC", "normal"), ("approve", "gate"), ("BUILD", "normal"), ("REVIEW", "normal"),
              ("SHIP", "normal"), ("approve", "gate"), ("LEARN", "normal")]
    widths = {"normal": 1.6, "gate": 1.25}
    x = 0.45
    prev = None
    for name, kind in stages:
        w = widths[kind]
        box(ax, x, 0.8, w, 1.0, name, kind=kind, size=14 if kind == "normal" else 12)
        if prev is not None:
            arrow(ax, (prev, 1.3), (x, 1.3))
        prev = x + w
        x += w + 0.3
    ax.text(6.5, 0.4, "yellow = a human signs.  everything else: the agent does it, proves it, writes it down.",
            ha="center", fontsize=11, color=INK)
    save(fig, "hero.png")


def pipeline() -> None:
    fig, ax = xkcd_canvas(13, 5.8)
    insight(ax, 6.5, 5.35, "the agent runs the line; a human signs only the spec and the prod deploy")
    stages = [("SPEC\nreqs, design,\ntasks", 0.3, 2.0, "normal"), ("approve\nspec", 2.45, 1.5, "gate"),
              ("BUILD\ntest first,\n1 task at a time", 4.25, 2.0, "normal"),
              ("REVIEW\nrun it +\nfresh reviewer", 6.6, 2.0, "normal"),
              ("SHIP\nDEV > STAGING", 8.95, 2.0, "normal"), ("approve\nprod", 11.1, 1.5, "gate")]
    for t, x, w, k in stages:
        box(ax, x, 3.0, w, 1.4, t, kind=k)
    for a, b in [(2.3, 2.45), (3.95, 4.25), (6.25, 6.6), (8.6, 8.95), (10.95, 11.1)]:
        arrow(ax, (a, 3.7), (b, 3.7))
    poly(ax, [(7.6, 3.0), (7.6, 2.45), (5.25, 2.45), (5.25, 3.0)], color=RED)
    ax.text(6.45, 2.05, "fail: back to build", ha="center", fontsize=11, color=RED)
    box(ax, 10.7, 0.45, 2.25, 1.1, "LEARN\ntest > lint > note", size=10.5)
    arrow(ax, (11.85, 3.0), (11.9, 1.5))
    poly(ax, [(10.7, 1.0), (1.3, 1.0), (1.3, 3.0)])
    ax.text(6.0, 0.6, "session-start hook shows the lessons to the next task", ha="center", fontsize=11)
    save(fig, "pipeline.png")


def sizing() -> None:
    fig, ax = xkcd_canvas(13, 6.4)
    insight(ax, 6.5, 6.0, "size the task first: ceremony follows risk, not habit")
    box(ax, 0.3, 3.0, 1.6, 1.0, "new task")
    box(ax, 2.6, 2.75, 3.0, 1.5, "< half a day and\nno schema / API\nchange?", size=11)
    box(ax, 6.6, 0.55, 3.0, 1.5, "> 1 week, several\ncomponents or\nother people?", size=11)
    arrow(ax, (1.9, 3.5), (2.6, 3.5))
    # S
    box(ax, 6.6, 4.35, 6.1, 1.2, "S  plan in one line > build > self-verify > ship\n   human gates: 1 (prod)", size=11)
    poly(ax, [(4.1, 4.25), (4.1, 4.95), (6.6, 4.95)])
    ax.text(4.25, 4.55, "yes", fontsize=11)
    # to second question
    poly(ax, [(4.1, 2.75), (4.1, 1.3), (6.6, 1.3)])
    ax.text(4.25, 2.0, "no", fontsize=11)
    # M and L
    box(ax, 10.3, 2.45, 2.4, 1.6, "M  spec.md\nfresh reviewer\nat the end\ngates: 2", size=11)
    box(ax, 10.3, 0.15, 2.4, 1.85, "L  requirements\n+ design + tasks\nharness loop,\nreview per task\ngates: 3", size=11)
    poly(ax, [(8.1, 2.05), (8.1, 3.25), (10.3, 3.25)])
    ax.text(8.25, 2.55, "no", fontsize=11)
    arrow(ax, (9.6, 1.0), (10.3, 1.0), label="yes")
    ax.text(0.3, 0.6, "unsure? pick the bigger size", fontsize=12, color=RED)
    save(fig, "sizing.png")


def build_loop() -> None:
    fig, ax = xkcd_canvas(13, 6.2)
    insight(ax, 6.5, 5.8, "each iteration: fresh context, one feature, proof, commit, exit")
    steps = [("orient\nprogress.md\ngit log", 0.4, 3.4), ("init.sh\nsmoke check", 2.9, 3.4),
             ("pick ONE\nfailing feature", 5.4, 3.4), ("test first\nthen code", 7.9, 3.4),
             ("verify like\na user", 10.4, 3.4), ("flip passes\ncommit, log", 10.4, 1.0)]
    for t, x, y in steps:
        box(ax, x, y, 2.1, 1.3, t, size=11)
    for a, b in [(2.5, 2.9), (5.0, 5.4), (7.5, 7.9), (10.0, 10.4)]:
        arrow(ax, (a, 4.05), (b, 4.05))
    arrow(ax, (11.45, 3.4), (11.45, 2.3))
    poly(ax, [(10.4, 1.65), (1.45, 1.65), (1.45, 3.4)])
    ax.text(5.8, 1.85, "exit; loop restarts with an empty context", ha="center", fontsize=11)
    ax.text(3.95, 3.15, "broken? fix that first", ha="center", fontsize=10)
    ax.add_patch(FancyBboxPatch((0.4, 0.05), 9.6, 1.1, boxstyle="round,pad=0.02,rounding_size=0.15",
                                fc="white", ec=RED, lw=2.0))
    ax.text(5.2, 0.6, "STOP.md: same feature failed 3x / human gate next / budget hit / spec contradicts itself",
            ha="center", va="center", fontsize=11, color=RED)
    save(fig, "build-loop.png")


def review() -> None:
    fig, ax = xkcd_canvas(13, 5.6)
    insight(ax, 6.5, 5.2, "authors grade themselves kindly, so a fresh reviewer gets the last word")
    box(ax, 0.3, 2.6, 2.2, 1.4, "author\nruns it\n(verify log)", size=11)
    frame(ax, 3.0, 1.9, 6.9, 2.85, "fresh reviewer sees only: spec + diff + log")
    box(ax, 3.3, 2.6, 2.6, 1.4, "stage 1\nmeets every AC?", size=11)
    box(ax, 6.9, 2.6, 2.7, 1.4, "stage 2\ncorrectness, security,\ngeo, perf, tests", size=10.5)
    box(ax, 10.5, 2.6, 2.2, 1.4, "verdict\nAPPROVE\nor CHANGES", size=11)
    arrow(ax, (2.5, 3.3), (3.3, 3.3))
    arrow(ax, (5.9, 3.3), (6.9, 3.3), label="pass")
    arrow(ax, (9.6, 3.3), (10.5, 3.3))
    poly(ax, [(4.6, 2.6), (4.6, 1.3), (1.4, 1.3), (1.4, 2.6)], color=RED)
    poly(ax, [(11.6, 2.6), (11.6, 0.7), (1.0, 0.7), (1.0, 2.6)], color=RED)
    ax.text(3.0, 1.0, "AC not met", fontsize=11, color=RED)
    ax.text(7.5, 0.35, "BLOCKER / MAJOR: fix, re-verify", fontsize=11, color=RED)
    save(fig, "review.png")


def ship() -> None:
    fig, ax = xkcd_canvas(13, 5.4)
    insight(ax, 6.5, 5.0, "one image, built once, promoted through three rooms")
    box(ax, 0.3, 2.4, 2.0, 1.3, "merge\nrequest\nCI: lint, test", size=11)
    box(ax, 3.0, 2.4, 2.0, 1.3, "image\n:<commit sha>", size=11)
    box(ax, 5.7, 2.4, 1.8, 1.3, "DEV\nauto on MR", size=11)
    box(ax, 8.1, 2.4, 1.9, 1.3, "STAGING\nauto on main", size=11)
    box(ax, 10.6, 2.4, 2.1, 1.3, "approve\n> PROD", kind="gate", size=12)
    for a, b in [(2.3, 3.0), (5.0, 5.7), (7.5, 8.1), (10.0, 10.6)]:
        arrow(ax, (a, 3.05), (b, 3.05))
    ax.text(6.6, 4.05, "migration up + down tested", ha="center", fontsize=10)
    ax.text(9.05, 4.05, "smoke + main flow", ha="center", fontsize=10)
    poly(ax, [(11.65, 2.4), (11.65, 1.3), (9.05, 1.3), (9.05, 2.4)], color=RED)
    ax.text(10.35, 0.95, "rollback: previous tag (+ down)", ha="center", fontsize=10.5, color=RED)
    box(ax, 0.3, 0.4, 5.6, 1.1, "after deploy: smoke prod, watch first run,\nrelease note, lessons.md", size=11)
    save(fig, "ship.png")


def ceremony_chart() -> None:
    plt.xkcd(scale=1, length=100, randomness=2)
    plt.rcParams.update({"font.family": "Humor Sans", "font.size": 13, "path.effects": []})
    fig, ax = plt.subplots(figsize=(9, 5))
    sizes = ["S", "M", "L"]
    docs = [0, 1, 3]
    gates = [1, 2, 3]
    xs = range(len(sizes))
    ax.bar([x - 0.18 for x in xs], docs, width=0.34, color=GREY, label="spec documents")
    ax.bar([x + 0.18 for x in xs], gates, width=0.34, color=RED, label="human gates")
    for x, label in zip(xs, ["self-verify", "1 fresh reviewer", "reviewer per task"]):
        ax.text(x, max(docs[x], gates[x]) + 0.15, label, ha="center", fontsize=11)
    ax.set_xticks(list(xs))
    ax.set_xticklabels(["S\n< half day", "M\n1-5 days", "L\n> 1 week"])
    ax.set_ylim(0, 4.4)
    ax.set_yticks([0, 1, 2, 3])
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left", fontsize=11)
    ax.set_title("paperwork grows with risk; human sign-offs never pass three", fontsize=13)
    save(fig, "ceremony.png")


def skill_graph() -> None:
    fig, ax = xkcd_canvas(13, 7.0)
    insight(ax, 6.5, 6.6, "every stage writes something the next one reads")
    skills = {"riffai-dev": (5.4, 5.2), "dev-spec": (0.3, 3.0), "dev-build": (2.85, 3.0),
              "dev-review": (5.4, 3.0), "dev-ship": (7.95, 3.0), "dev-learn": (10.5, 3.0)}
    for name, (x, y) in skills.items():
        box(ax, x, y, 2.4, 0.9, name, size=12)
    names = ["CLAUDE.md", "docs/specs/", "harness/", "merge request", "tests + lint", "docs/lessons/"]
    arts = {n: (0.35 + i * 2.1, 0.6) for i, n in enumerate(names)}
    for name, (x, y) in arts.items():
        ax.add_patch(Rectangle((x, y), 1.85, 0.75, fc="white", ec=INK, lw=1.2))
        ax.text(x + 0.925, y + 0.375, name, ha="center", va="center", fontsize=10)
    frame(ax, 0.15, 0.4, 12.75, 1.15, None)
    ax.text(0.2, 0.05, "files in your repo", fontsize=10.5)
    for name in ["dev-spec", "dev-build", "dev-review", "dev-ship", "dev-learn"]:
        x, y = skills[name]
        arrow(ax, (6.6, 5.2), (x + 1.1, y + 0.9))
    ax.text(8.3, 4.55, "sizes the task, routes", fontsize=10)

    def mid(n, kind):
        return (skills[n][0] + 1.1, skills[n][1]) if kind == "s" else (arts[n][0] + 0.925, arts[n][1] + 0.75)

    writes = [("dev-spec", "docs/specs/"), ("dev-build", "harness/"), ("dev-review", "merge request"),
              ("dev-learn", "tests + lint"), ("dev-learn", "docs/lessons/")]
    reads = [("docs/lessons/", "dev-spec"), ("CLAUDE.md", "dev-spec"), ("docs/specs/", "dev-build")]
    for s, a in writes:
        arrow(ax, mid(s, "s"), mid(a, "a"))
    for a, s in reads:
        p, q = mid(a, "a"), mid(s, "s")
        ax.add_patch(FancyArrowPatch(p, (q[0] - 0.4, q[1]), arrowstyle="-|>", mutation_scale=14,
                                     lw=1.3, color=INK, ls="--"))
    ax.text(0.3, 6.0, "solid = writes\ndashed = reads", fontsize=10.5)
    save(fig, "skill-graph.png")


def anatomy() -> None:
    fig, ax = xkcd_canvas(13, 6.6)
    insight(ax, 6.5, 6.2, "one install, four kinds of parts: you type commands, hooks keep everyone honest")
    cols = [
        ("COMMANDS  (you type)", ["/riffai-dev:dev", "/riffai-dev:spec", "/riffai-dev:build", "/riffai-dev:review",
                                  "/riffai-dev:ship", "/riffai-dev:learn", "/riffai-dev:autopilot"]),
        ("SKILLS  (the playbook)", ["riffai-dev", "riffai-dev-spec", "riffai-dev-build", "riffai-dev-review",
                                    "riffai-dev-ship", "riffai-dev-learn"]),
        ("AGENTS  (fresh eyes)", ["explorer", "spec-analyst", "compliance-reviewer", "quality-reviewer",
                                  "security-reviewer", "data-reviewer"]),
    ]
    for i, (title, items) in enumerate(cols):
        x = 0.3 + i * 3.3
        frame(ax, x, 0.35, 3.0, 5.3, None)
        ax.text(x + 1.5, 5.25, title, ha="center", fontsize=11.5)
        for j, item in enumerate(items):
            ax.text(x + 1.5, 4.6 - j * 0.6, item, ha="center", fontsize=11)
    for i in range(2):
        arrow(ax, (3.3 + i * 3.3, 3.0), (3.6 + i * 3.3, 3.0))
    box(ax, 10.3, 3.3, 2.5, 2.3, "SessionStart\nhook\n\niron laws +\nrepo lessons", size=11)
    box(ax, 10.3, 0.35, 2.5, 2.6, "PreToolUse\nguard\n\npush main, prod,\nterraform, DROP\n= ask a human", size=10.5)
    ax.add_patch(FancyBboxPatch((10.3, 0.35), 2.5, 2.6, boxstyle="round,pad=0.02,rounding_size=0.15",
                                fc="none", ec=RED, lw=2.0))
    save(fig, "anatomy.png")


def learn_ladder() -> None:
    fig, ax = xkcd_canvas(13, 5.8)
    insight(ax, 6.5, 5.4, "store a lesson in the cheapest form that stops the repeat: climb only as high as needed")
    steps = [("1  TEST", "fails if the bug\ncomes back", 0.4, 0.4),
             ("2  LINT / CI CHECK", "blocks the pattern\neverywhere", 3.5, 1.3),
             ("3  CLAUDE.md RULE", "every task in\nthis repo reads it", 6.6, 2.2),
             ("4  LESSON FILE", "the why that a\ncheck can't hold", 9.7, 3.1)]
    for title, sub, x, y in steps:
        box(ax, x, y, 2.9, 1.5, f"{title}\n{sub}", size=11)
    for (_, _, x1, y1), (_, _, x2, y2) in zip(steps, steps[1:]):
        arrow(ax, (x1 + 2.9, y1 + 1.1), (x2, y2 + 0.4))
    ax.text(1.85, 2.3, "works without\nanyone reading it", ha="center", fontsize=11)
    ax.text(11.1, 1.0, "nothing qualifies?\nwrite nothing", ha="center", fontsize=11, color=RED)
    save(fig, "learn-ladder.png")


if __name__ == "__main__":
    ensure_fonts()
    hero()
    for fn in (pipeline, sizing, build_loop, review, ship, ceremony_chart, skill_graph, anatomy, learn_ladder):
        fn()
