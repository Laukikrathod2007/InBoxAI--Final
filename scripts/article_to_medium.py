"""Turn docs/ARTICLE.md into a page you can copy-paste into Medium.

Medium's editor does not render Markdown on paste, and it has no tables.
This script:
  * converts the Markdown to plain HTML (headings, bold, links, lists, code),
  * renders every Markdown table to a PNG in docs/images/medium/,
  * writes docs/medium_paste.html and opens it in your browser.

Then: Ctrl+A, Ctrl+C in the browser, Ctrl+V into a new Medium story.
Images can't be pasted from your disk, so each one is replaced by a
"INSERT IMAGE" line telling you which file to upload there.

    python scripts/article_to_medium.py
"""
from __future__ import annotations

import html
import re
import webbrowser
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "ARTICLE.md"
OUT = ROOT / "docs" / "medium_paste.html"
TABLE_DIR = ROOT / "docs" / "images" / "medium"


def inline(text: str) -> str:
    """Bold, italic, inline code and links. Escapes HTML first."""
    codes: list[str] = []

    def stash(m: re.Match) -> str:
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", stash, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def strip_md(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    return text.strip()


def render_table(rows: list[list[str]], path: Path) -> None:
    """Draw a clean table PNG. Header row bold; cells that were **bold** stay bold."""
    n_cols = len(rows[0])
    text = [[strip_md(c) for c in r] for r in rows]

    def wrap(t: str) -> str:  # split long cells into two lines near the middle
        if len(t) <= 16 or " " not in t:
            return t
        mid = len(t) // 2
        spaces = [i for i, ch in enumerate(t) if ch == " "]
        cut = min(spaces, key=lambda i: abs(i - mid))
        return t[:cut] + "\n" + t[cut + 1:]

    text = [[wrap(c) for c in r] for r in text]
    bold = [
        [ri == 0 or (c.strip().startswith("**") and c.strip().endswith("**")) for c in r]
        for ri, r in enumerate(rows)
    ]
    font, dpi = 15, 220
    pad_x, line_h = 12, 22  # points

    # Measure every cell's real width in points.
    probe = plt.figure(dpi=dpi)
    renderer = probe.canvas.get_renderer()
    widths = [[0.0] * n_cols for _ in rows]
    for ri, r in enumerate(text):
        for ci, t in enumerate(r):
            artist = probe.text(0, 0, t, fontsize=font, weight="bold" if bold[ri][ci] else "normal")
            widths[ri][ci] = artist.get_window_extent(renderer).width * 72 / dpi
    plt.close(probe)
    col_w = [max(widths[ri][ci] for ri in range(len(rows))) + 2 * pad_x for ci in range(n_cols)]

    heights = [line_h * (max(c.count("\n") for c in r) + 1) + 16 for r in text]
    total_w, total_h = sum(col_w), sum(heights)
    fig = plt.figure(figsize=(total_w / 72, total_h / 72), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, total_w)
    ax.set_ylim(total_h, 0)
    ax.axis("off")

    y = 0.0
    for ri, r in enumerate(text):
        row_h = heights[ri]
        if ri == 0:
            ax.add_patch(plt.Rectangle((0, 0), total_w, row_h, color="#f2f2f2", lw=0))
        x = 0.0
        for ci, t in enumerate(r):
            ax.text(x + pad_x, y + row_h / 2, t, fontsize=font, va="center", ha="left",
                    color="#222222", weight="bold" if bold[ri][ci] else "normal")
            x += col_w[ci]
        ax.plot([0, total_w], [y + row_h, y + row_h], color="#dddddd", lw=0.8)
        y += row_h

    fig.savefig(path, facecolor="white", bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)


IMAGE_NAMES = {
    "cover.png": "COVER IMAGE",
    "architecture.png": "ARCHITECTURE DIAGRAM",
    "false_hide_by_version.png": "RESULTS CHART",
    "gmail_signals.png": "GMAIL SIGNALS CHART",
    "app-needs-you.png": "\u201cNEEDS YOU\u201d SCREENSHOT",
}


def image_slot(filename: str, caption: str) -> str:
    name = Path(filename).name
    label = IMAGE_NAMES.get(name)
    if label is None and name.startswith("table_"):
        label = f"TABLE {name[6:-4]}"
    label = label or "IMAGE"
    out = f"<p>[INSERT {html.escape(label)} HERE: {html.escape(name)}]</p>"
    if caption:
        out += f"<p><em>{inline(caption)}</em></p>"
    return out


def convert(md: str) -> str:
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    table_n = 0
    TABLE_DIR.mkdir(parents=True, exist_ok=True)

    while i < len(lines):
        line = lines[i]
        s = line.strip()

        if not s:
            i += 1
            continue

        if s.startswith("```"):  # code block
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            out.append(f"<pre>{html.escape(chr(10).join(buf))}</pre>")
            continue

        img = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", s)
        if img:  # image, with an optional *caption* on the next line
            caption = ""
            if i + 1 < len(lines) and re.fullmatch(r"\*[^*].*\*", lines[i + 1].strip()):
                caption = lines[i + 1].strip()[1:-1]
                i += 1
            out.append(image_slot("docs/" + img.group(2), caption))
            i += 1
            continue

        if s.startswith("|"):  # table -> PNG
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            table_n += 1
            path = TABLE_DIR / f"table_{table_n}.png"
            render_table(rows, path)
            out.append(image_slot(str(path.relative_to(ROOT)).replace("\\", "/"), ""))
            continue

        if s == "---":
            out.append("<hr>")
            i += 1
            continue

        h = re.match(r"(#{1,6})\s+(.*)", s)
        if h:
            # Medium has two heading sizes: H1 = title / big, H2+ = small.
            level = {1: 1, 2: 3, 3: 4}.get(len(h.group(1)), 4)
            out.append(f"<h{level}>{inline(h.group(2))}</h{level}>")
            i += 1
            continue

        if re.match(r"(\d+\.|[-*])\s+", s):  # list
            ordered = bool(re.match(r"\d+\.", s))
            tag = "ol" if ordered else "ul"
            items = []
            while i < len(lines) and re.match(r"\s*(\d+\.|[-*])\s+", lines[i]):
                items.append(re.sub(r"\s*(\d+\.|[-*])\s+", "", lines[i], count=1))
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(t)}</li>" for t in items) + f"</{tag}>")
            continue

        buf = [s]  # paragraph
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(
            r"(#|```|\||!\[|---|\d+\.\s|[-*]\s)", lines[i].strip()
        ):
            buf.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(buf))}</p>")

    return "\n".join(out)


def main() -> None:
    import sys

    src = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else SRC
    body = convert(src.read_text(encoding="utf-8"))
    page = f"""<!doctype html><html><head><meta charset="utf-8">
<title>Copy into Medium</title>
<style>body{{max-width:720px;margin:40px auto;font-family:Georgia,serif;line-height:1.6;color:#222}}
pre{{background:#f4f4f4;padding:12px;white-space:pre-wrap}}</style></head>
<body>{body}</body></html>"""
    OUT.write_text(page, encoding="utf-8")
    print(f"Wrote {OUT}")
    print(f"Table images in {TABLE_DIR}")
    webbrowser.open(OUT.as_uri())


if __name__ == "__main__":
    main()
