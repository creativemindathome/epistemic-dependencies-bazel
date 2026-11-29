"""Figure kit used by docs/gen_fig1.py: hand-placed SVG figures.

720-wide viewBox, hairline strokes, ink/graphite/mute/rule plus one accent, sans labels,
mono annotations, and optionally a header tag and a "fig. N — claim" caption.

Use it from a gen_figN.py next to this file:

    from fig import Fig, INK, GRA, MUTE, RULE, ACC, TINT, PAPER

    f = Fig(h=420, tag="where the compression happens", aria="Two pipelines ...")
    b = f.box(60, 100, 120, 26, "Feed Forward")
    f.arrow(b.cx, b.bottom + 24, b.cx, b.bottom)
    f.caption("the retina compresses before the brain pays", source="schematic; counts: ...")
    f.save("figs/fig3-compression.svg")

Keep the literal "fig. N" when an assemble.py renumbers figures; pass n=3 for a standalone one.
Every number you draw comes from your data or config, never typed in by hand.
"""
import math
import random
from dataclasses import dataclass
from html import escape
from pathlib import Path

INK, GRA, MUTE, RULE = "#111111", "#555555", "#9a9a9a", "#d6d6d6"
ACC, TINT, PAPER, WHITE = "#2443d6", "#e9edfb", "#f2f2f2", "#ffffff"
SANS = 'Inter,"Helvetica Neue",Helvetica,Arial,sans-serif'
MONO = '"IBM Plex Mono","SFMono-Regular",Menlo,monospace'
STYLE = f"""<style>
.s{{font-family:{SANS};font-size:12.5px;fill:{INK}}}
.sg{{font-family:{SANS};font-size:12.5px;fill:{GRA}}}
.sa{{font-family:{SANS};font-size:12.5px;fill:{ACC}}}
.m{{font-family:{MONO};font-size:10px;fill:{GRA}}}
.mm{{font-family:{MONO};font-size:10px;fill:{MUTE}}}
.mi{{font-family:{MONO};font-size:10px;fill:{INK}}}
.ma{{font-family:{MONO};font-size:10px;fill:{ACC}}}
</style>"""


def tw(s, cls="m"):
    """Rough rendered width of a label, for layout. Sans 12.5px ~6.9px/char, mono 10px ~6px/char."""
    return len(s) * (6.9 if cls.startswith("s") else 6.0)


@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    @property
    def top(self):
        return self.y

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def left(self):
        return self.x

    @property
    def right(self):
        return self.x + self.w


class Fig:
    """h may change after construction (f.h = 520): the viewBox is written by svg(). Set the final h
    before caption(), which places itself from the bottom edge."""

    def __init__(self, h, tag, aria, n="N", w=720, accent_tag=False):
        self.w, self.h, self.n, self.aria, self.o = w, h, n, aria, []
        self.text(24, 20, f"fig. {n} · {tag}", "ma" if accent_tag else "mm")
        self.line(24, 28, w - 24, 28, ACC if accent_tag else RULE, 1)

    def add(self, s):
        self.o.append(s)

    # primitives -------------------------------------------------------------------------
    def text(self, x, y, s, cls="m", anchor=None):
        a = f' text-anchor="{anchor}"' if anchor else ""
        self.add(f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}"{a}>{escape(s)}</text>')

    def line(self, x1, y1, x2, y2, stroke=INK, w=1.0, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                 f'stroke="{stroke}" stroke-width="{w}"{d}/>')

    def poly(self, pts, stroke=INK, w=1.0, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.add(f'<polyline points="{p}" fill="none" stroke="{stroke}" stroke-width="{w}"{d}/>')

    def path(self, d, stroke=INK, w=1.0, fill="none", dash=None):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"{da}/>')

    def rect(self, x, y, w, h, fill="none", stroke=INK, sw=1.0, dash=None):
        s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}"{s}{d}/>')

    def sq(self, x, y, s=3, fill=INK):
        """Point marker: a small square, never a circle."""
        self.add(f'<rect x="{x - s / 2:.1f}" y="{y - s / 2:.1f}" width="{s}" height="{s}" fill="{fill}"/>')

    def head(self, x, y, angle, stroke=INK, w=1.0):
        """Open 5px chevron pointing along angle (radians) with its tip at (x, y)."""
        self.poly([(x - 5 * math.cos(angle - 0.45), y - 5 * math.sin(angle - 0.45)), (x, y),
                   (x - 5 * math.cos(angle + 0.45), y - 5 * math.sin(angle + 0.45))], stroke, w)

    def arrow(self, x1, y1, x2, y2, stroke=INK, w=1.0, dash=None):
        self.line(x1, y1, x2, y2, stroke, w, dash)
        self.head(x2, y2, math.atan2(y2 - y1, x2 - x1), stroke, w)

    def route(self, pts, stroke=INK, w=1.0, dash=None):
        """Orthogonal connector through pts, chevron on the last segment (residuals, bypasses)."""
        self.poly(pts, stroke, w, dash)
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        self.head(x2, y2, math.atan2(y2 - y1, x2 - x1), stroke, w)

    # architecture marks -----------------------------------------------------------------
    def box(self, x, y, w, h, label=None, cls="s", stroke=INK, sw=1.0, fill=WHITE, dash=None):
        """An operation: square corners, one real op name, centred. label=None draws a bare frame."""
        self.rect(x, y, w, h, fill, stroke, sw, dash)
        if label:
            self.text(x + w / 2, y + h / 2 + 4.3, label, cls, "middle")
        return Box(x, y, w, h)

    def stack(self, x, y, w, h, label=None, k=2, d=4, cls="s", stroke=INK, fill=WHITE):
        """k parallel copies drawn as offset outlines behind one box (heads, experts, frames)."""
        for i in range(k, 0, -1):
            self.rect(x + i * d, y - i * d, w, h, WHITE, MUTE if i > 1 else GRA, 0.75)
        return self.box(x, y, w, h, label, cls, stroke, 1.0, fill)

    def bracket(self, x, y0, y1, label, cls="s", tick=5):
        """Repeat bracket on the left of a block: '[' plus a label such as N×."""
        self.poly([(x + tick, y0), (x, y0), (x, y1), (x + tick, y1)], GRA, 0.75)
        self.text(x - 6, (y0 + y1) / 2 + 4, label, cls, "end")

    def oplus(self, cx, cy, r=6, stroke=INK):
        """Element-wise add, drawn as its symbol."""
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{WHITE}" stroke="{stroke}" stroke-width="1"/>')
        self.line(cx - r, cy, cx + r, cy, stroke, 1)
        self.line(cx, cy - r, cx, cy + r, stroke, 1)

    def wave(self, x, y, w, h, stroke=INK):
        """A sinusoid glyph in a frame: positional encoding, a signal."""
        self.rect(x, y, w, h, WHITE, stroke, 0.75)
        pts = [(x + 2 + i * (w - 4) / 24, y + h / 2 - (h / 2 - 3) * math.sin(i / 24 * 2 * math.pi))
               for i in range(25)]
        self.poly(pts, stroke, 0.9)

    def grid(self, x, y, rows, cols, cell, fill=None, stroke=INK, sw=0.6, dash=None, ch=None):
        """Cells of a sensor, patch grid, token row or matrix. cell is the width, ch the height
        (default square), so a 1×197 token row or a 768-long vector is grid(x, y, 1, n, w / n, ch=12).
        fill(i, j) -> colour, None, or 'skip'."""
        ch = ch or cell
        for i in range(rows):
            for j in range(cols):
                c = fill(i, j) if fill else "none"
                if c == "skip":
                    continue
                self.rect(x + j * cell, y + i * ch, cell, ch, c or "none", stroke, sw, dash)

    def stipple(self, x, y, w, h, n, seed=0, s=2, fill=GRA, weight=None):
        """A field of points: the world, a scene, a cloud. weight(u, v) in [0,1] thins it (u, v in [0,1])."""
        rng = random.Random(seed)
        kept = 0
        while kept < n:
            u, v = rng.random(), rng.random()
            if weight and rng.random() > weight(u, v):
                continue
            self.sq(x + u * w, y + v * h, s, fill)
            kept += 1

    def zoom(self, a, b, stroke=RULE):
        """Dashed lines from the right corners of box a to the left corners of box b."""
        self.line(a.right, a.top, b.left, b.top, stroke, 0.75, "3 3")
        self.line(a.right, a.bottom, b.left, b.bottom, stroke, 0.75, "3 3")

    def colhead(self, x0, x1, y, label, cls="mm", stroke=RULE):
        """Column or row tag with a rule beneath, like the site's column heads."""
        self.text(x0, y, label, cls)
        self.line(x0, y + 8, x1, y + 8, stroke, 1)

    def lanes(self, names, y0, dy, x0=120, x1=696, label_x=24):
        """Swimlanes for sequence figures: one hairline per actor with its name and a mono subtitle at the left.
        names is [(name, subtitle), ...]; returns {name: y} so steps can be placed with lane(name)."""
        ys = {}
        for i, (name, sub) in enumerate(names):
            y = y0 + i * dy
            self.line(x0 - 6, y, x1, y, RULE, 0.75)
            self.text(label_x, y - 2, name, "s")
            if sub:
                self.text(label_x, y + 12, sub, "mm")
            ys[name] = y
        return ys

    def step(self, x, y, w, h, lines, cls_first="mi", cls_rest="mm", n=None, **kw):
        """A step box centred on a lane: first line in mono ink, the rest mono grey, an optional step number above."""
        b = self.box(x, y - h / 2, w, h, None, **kw)
        for k, t in enumerate(lines):
            self.text(x + 5, y - h / 2 + 14 + k * 13, t, cls_first if k == 0 else cls_rest)
        if n is not None:
            self.text(x + 2, y - h / 2 - 6, str(n), "mm")
        return b

    # finishing --------------------------------------------------------------------------
    def caption(self, text, source=None):
        """Caption plus source lines (a string, or a list for up to three lines) at the bottom."""
        src = [source] if isinstance(source, str) else list(source or [])
        y = self.h - 14 - 16 * len(src)
        self.text(24, y, f"fig. {self.n} — {text}", "m")
        for k, s in enumerate(src):
            self.text(24, y + 16 * (k + 1), s, "mm")

    def svg(self):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="100%" '
                f'role="img" aria-label="{escape(self.aria)}">')
        return "\n".join([head, STYLE] + self.o + ["</svg>"]) + "\n"

    def save(self, path):
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self.svg())
        return p
