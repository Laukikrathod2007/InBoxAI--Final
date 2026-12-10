"""Build the cover, charts and diagram for docs/ARTICLE.md, styled like the landing page.

  python scripts/make_article_images.py

Numbers come from DECISIONS.md and the eval runs on the two hand-labelled real sets.
Every image is checked for overlapping or clipped text before it is saved.
"""
import shutil
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)

# Landing page palette (Tailwind slate / violet / rose / emerald / amber)
INK, BODY, MUTED, LINE = "#0f172a", "#334155", "#64748b", "#e2e8f0"
VIOLET, VIOLET_BG = "#7c3aed", "#f5f3ff"
RED, RED_BG = "#e11d48", "#fff1f2"
GREEN, GREEN_BG = "#059669", "#ecfdf5"
AMBER, AMBER_BG = "#d97706", "#fffbeb"
CARD, BG = "#ffffff", "#faf9ff"
DPI = 200

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 13, "text.color": INK,
    "axes.edgecolor": LINE, "axes.labelcolor": MUTED, "xtick.color": MUTED,
    "ytick.color": BODY, "axes.spines.top": False, "axes.spines.right": False,
    "axes.spines.left": False, "figure.facecolor": BG, "axes.facecolor": BG,
})


def check_and_save(fig, name):
    """Fail loudly if any two texts overlap or a text leaves the canvas."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    W, H = fig.bbox.width, fig.bbox.height
    texts = [t for t in fig.findobj(matplotlib.text.Text) if t.get_visible() and t.get_text().strip()]
    boxes = [(t, t.get_window_extent(r)) for t in texts]
    problems = []
    for t, b in boxes:
        if b.x0 < 0 or b.y0 < 0 or b.x1 > W or b.y1 > H:
            problems.append(f"clipped: {t.get_text()!r}")
    for (t1, b1), (t2, b2) in combinations(boxes, 2):
        if b1.overlaps(b2):
            problems.append(f"overlap: {t1.get_text()!r} / {t2.get_text()!r}")
    if problems:
        raise SystemExit(f"{name}:\n  " + "\n  ".join(problems))
    fig.savefig(OUT / name, facecolor=fig.get_facecolor())
    plt.close(fig)


def card(ax, x, y, w, h, fc=CARD, ec=LINE, lw=1.6, r=0.18, z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, zorder=z))


def header(fig, title, subtitle):
    fig.text(0.045, 0.93, title, fontsize=22, fontweight="bold", va="top")
    fig.text(0.045, 0.855, subtitle, fontsize=13.5, color=MUTED, va="top")


def footer(fig, text):
    fig.text(0.045, 0.035, text, fontsize=10.5, color=MUTED)


# ---------------------------------------------------------------- cover
def cover():
    fig = plt.figure(figsize=(14, 7), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 7)
    ax.axis("off")

    ax.text(0.9, 6.25, "InBoxIQ", fontsize=15, fontweight="bold", color=VIOLET)
    ax.text(0.9, 5.45, "How much important mail my AI email agent hid",
            fontsize=27, fontweight="bold")
    ax.text(0.9, 4.95, "Measured on my own Gmail. Every email labelled by hand.",
            fontsize=15, color=MUTED)

    cards = [
        ("57.6%", "Before", "19 of 33 important emails hidden", RED, RED_BG),
        ("0.0%", "After the fix", "same 50 emails used to design it", GREEN, GREEN_BG),
        ("6.2%", "After the fix, new mail", "1 of 16 on 50 emails it never saw", AMBER, AMBER_BG),
    ]
    w, gap, x0 = 3.75, 0.45, 0.9
    for i, (num, head, sub, c, cbg) in enumerate(cards):
        x = x0 + i * (w + gap)
        card(ax, x, 0.75, w, 3.55, fc=CARD, ec=LINE, r=0.3)
        card(ax, x + 0.3, 3.55, 1.0 + 0.11 * len(head), 0.48, fc=cbg, ec="none", r=0.22, z=2)
        ax.text(x + 0.45, 3.79, head, fontsize=12.5, fontweight="bold", color=c, va="center", zorder=3)
        ax.text(x + 0.3, 2.35, num, fontsize=56, fontweight="bold", color=c, va="center")
        ax.text(x + 0.32, 1.2, sub, fontsize=12.5, color=BODY, va="center")
    check_and_save(fig, "cover.png")


# ---------------------------------------------------------------- versions
def versions():
    rows = [  # label, wrongly hidden, junk hidden, colour
        ("Original version", 57.6, 52.9, RED),
        ("Rules tuned on synthetic mail", 30.3, 29.4, RED),
        ("Llama 3 allowed to archive", 21.2, 47.1, RED),
        ("Only explicit labels can hide", 0.0, 17.6, GREEN),
        ("Same version, 50 new emails", 6.2, 2.9, AMBER),
    ]
    fig, ax = plt.subplots(figsize=(14, 7.6), dpi=DPI)
    fig.subplots_adjust(left=0.27, right=0.78, top=0.74, bottom=0.13)
    header(fig, "Important mail wrongly hidden, after each change",
           "Lower is better. Doing nothing at all would score 0%.")
    y = list(range(len(rows)))[::-1]
    for yi, (label, bad, junk, c) in zip(y, rows):
        ax.barh(yi, 70, height=0.62, color="#f1f5f9", zorder=1)
        ax.barh(yi, max(bad, 0.6), height=0.62, color=c, zorder=2)
        ax.text(max(bad, 0.6) + 1.2, yi, f"{bad:.1f}%", va="center", fontsize=15,
                fontweight="bold", color=c, zorder=3)
        ax.text(1.12, yi, f"{junk:.1f}%", transform=ax.get_yaxis_transform(),
                va="center", ha="left", fontsize=13.5, color=BODY)
    ax.text(1.12, len(rows) - 0.35, "Junk hidden", transform=ax.get_yaxis_transform(),
            ha="left", fontsize=11.5, color=MUTED, fontweight="bold")
    ax.axhline(0.5, color=LINE, lw=1.4, ls=(0, (4, 4)))
    ax.set_yticks(y, [r[0] for r in rows], fontsize=14)
    ax.set_xlim(0, 70)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=12)
    footer(fig, "Top four rows: 50 hand-labelled emails used while fixing. Bottom row: 50 newer emails, "
                "never used for tuning.")
    check_and_save(fig, "false_hide_by_version.png")


# ---------------------------------------------------------------- signals
def signals():
    rows = [  # label, junk caught, needs-action lost
        ("List-Unsubscribe header", 94.1, 80.0),
        ("Promotions or Social tab", 64.7, 46.7),
        ("Gmail Promotions tab", 52.9, 20.0),
        ("InBoxIQ today", 17.6, 0.0),
    ]
    fig, ax = plt.subplots(figsize=(14, 7.6), dpi=DPI)
    fig.subplots_adjust(left=0.24, right=0.93, top=0.70, bottom=0.08)
    header(fig, "Gmail's own signals catch junk, and important mail with it",
           "What each signal would do if it alone decided what to hide (50 labelled emails)")
    fig.patches.append(FancyBboxPatch((0.045, 0.745), 0.018, 0.03, boxstyle="round,pad=0,rounding_size=0.004",
                                      transform=fig.transFigure, fc=VIOLET, ec="none"))
    fig.text(0.07, 0.76, "Junk caught (good)", fontsize=12.5, color=BODY, va="center")
    fig.patches.append(FancyBboxPatch((0.24, 0.745), 0.018, 0.03, boxstyle="round,pad=0,rounding_size=0.004",
                                      transform=fig.transFigure, fc=RED, ec="none"))
    fig.text(0.265, 0.76, "Needs-action mail hidden (bad)", fontsize=12.5, color=BODY, va="center")

    h = 0.34
    y = list(range(len(rows)))[::-1]
    for yi, (label, junk, lost) in zip(y, rows):
        ax.barh(yi + h / 2 + 0.02, junk, height=h, color=VIOLET)
        ax.barh(yi - h / 2 - 0.02, max(lost, 0.6), height=h, color=RED if lost else GREEN)
        ax.text(junk + 1, yi + h / 2 + 0.02, f"{junk:.1f}%", va="center", fontsize=13, color=VIOLET,
                fontweight="bold")
        ax.text(max(lost, 0.6) + 1, yi - h / 2 - 0.02, f"{lost:.1f}%", va="center", fontsize=13,
                color=RED if lost else GREEN, fontweight="bold")
    ax.set_yticks(y, [r[0] for r in rows], fontsize=14)
    ax.set_xlim(0, 108)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=12)
    check_and_save(fig, "gmail_signals.png")


# ---------------------------------------------------------------- architecture
def architecture():
    fig = plt.figure(figsize=(14, 8), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8)
    ax.axis("off")
    ax.text(0.6, 7.35, "How InBoxIQ handles each email", fontsize=22, fontweight="bold")
    ax.text(0.6, 6.85, "Only an explicit signal can hide mail. Anything unsure stays where you can see it.",
            fontsize=13.5, color=MUTED)

    def step(x, y, num, title, sub, w=2.75, h=1.45):
        card(ax, x, y, w, h, r=0.2)
        if num:
            ax.add_patch(plt.Circle((x + 0.42, y + h - 0.42), 0.22, color=VIOLET, zorder=3))
            ax.text(x + 0.42, y + h - 0.42, num, ha="center", va="center", fontsize=11.5,
                    fontweight="bold", color="white", zorder=4)
        ax.text(x + (0.78 if num else 0.3), y + h - 0.42, title, va="center", fontsize=15,
                fontweight="bold", zorder=4)
        ax.text(x + 0.3, y + 0.42, sub, va="center", fontsize=11.5, color=MUTED, zorder=4)

    def arrow(p1, p2, color=BODY, ls="-"):
        ax.annotate("", xy=p2, xytext=p1, zorder=2,
                    arrowprops=dict(arrowstyle="-|>,head_width=0.3,head_length=0.55",
                                    color=color, lw=2, ls=ls, shrinkA=0, shrinkB=0))

    def pill(x, y, text, color, bg):
        ax.text(x, y, text, ha="center", va="center", fontsize=11.5, color=color, fontweight="bold",
                zorder=5, bbox=dict(boxstyle="round,pad=0.35,rounding_size=0.6", fc=bg, ec=color, lw=1.2))

    # Row 1: the pipeline
    Y, W, H = 4.55, 2.75, 1.45
    xs = [0.6, 4.0, 7.4, 10.8]
    step(xs[0], Y, "", "Gmail", "new message + thread")
    step(xs[1], Y, "1", "Rules", "deterministic, instant")
    step(xs[2], Y, "2", "Llama 3", "local, via Ollama")
    step(xs[3], Y, "3", "Decision", "plain Python code")
    mid = Y + H / 2
    for a, b in zip(xs, xs[1:]):
        arrow((a + W + 0.08, mid), (b - 0.08, mid))
    pill((xs[1] + W + xs[2]) / 2, mid + 0.55, "unclear", BODY, CARD)

    # Row 2: outcomes
    oy, oh = 1.9, 1.3
    card(ax, 0.6, oy, 6.15, oh, fc=RED_BG, ec=RED, r=0.2)
    ax.text(0.95, oy + oh - 0.42, "Hide (suggested)", fontsize=15, fontweight="bold", color=RED, va="center")
    ax.text(0.95, oy + 0.4, "only on an obvious promo or an explicit spam label", fontsize=11.5,
            color=BODY, va="center")
    card(ax, 7.25, oy, 6.3, oh, fc=GREEN_BG, ec=GREEN, r=0.2)
    ax.text(7.6, oy + oh - 0.42, "Stays visible", fontsize=15, fontweight="bold", color=GREEN, va="center")
    ax.text(7.6, oy + 0.4, "\"Needs you\" or FYI, including every unsure case", fontsize=11.5,
            color=BODY, va="center")

    # Rules -> Hide (straight down), Decision -> Hide (down-left), Decision -> Visible (down)
    rx = xs[1] + W / 2
    arrow((rx, Y - 0.06), (rx, oy + oh + 0.06), RED)
    pill(rx, (Y + oy + oh) / 2, "\"% off\" subject", RED, CARD)
    dx = xs[3] + 0.7
    arrow((dx, Y - 0.06), (5.9, oy + oh + 0.06), RED)
    pill((dx + 5.9) / 2, (Y + oy + oh) / 2, "promo / spam label", RED, CARD)
    vx = xs[3] + 2.0
    arrow((vx, Y - 0.06), (vx, oy + oh + 0.06), GREEN)
    pill(vx + 0.05, (Y + oy + oh) / 2, "unsure or important", GREEN, CARD)

    # Row 3: what "hide" means in each mode
    card(ax, 0.6, 0.35, 6.15, 1.05, fc=VIOLET_BG, ec=VIOLET, lw=1.3, r=0.18)
    ax.text(0.95, 1.05, "assist (default): only logged, Gmail untouched", fontsize=11.5,
            color=VIOLET, fontweight="bold", va="center")
    ax.text(0.95, 0.66, "autonomous (opt-in): archive, audit log, one-click undo", fontsize=11.5,
            color=VIOLET, va="center")
    arrow((3.67, oy - 0.04), (3.67, 1.44), VIOLET)
    check_and_save(fig, "architecture.png")


def screenshots():
    src = ROOT / ".gstack" / "browse-reports" / "ui"
    for name in ("landing-hero.png", "app-needs-you.png"):
        if (src / name).exists():
            shutil.copy(src / name, OUT / name)


if __name__ == "__main__":
    cover()
    versions()
    signals()
    architecture()
    screenshots()
    stale = OUT / "landing-full.png"
    if stale.exists():
        stale.unlink()
    print("ok:", sorted(p.name for p in OUT.iterdir()))
