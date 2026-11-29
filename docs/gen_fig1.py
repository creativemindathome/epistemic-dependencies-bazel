"""fig. 1: lines go to relations, relations are Bazel targets, and every belief carries the lines it rests on.

    python3 docs/gen_fig1.py        writes docs/fig1-flow.svg

The content is a real run of the template's first three seed lines (the template now adds three protective lines
that the figure leaves out): `tre init`, then
    ./tre put F   '["member","ada"]'                          --trace appointed
    ./tre put X   '["member","X"]'                            --trace self-appointed
    ./tre put ada '["reviews","?m"]' --if '["member","?m"]'   --trace "every member reviews"
and the supports printed by `./tre show founder member reviews`. The relation `rule`, read by every relation, is left
out of the drawing.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fig import ACC, GRA, MUTE, RULE, Fig  # noqa: E402  (fig.py: the house figure kit, copied here)

f = Fig(h=292, n=1, tag="",
        aria="Six lines, three from the genesis and three from agents, go to the relations their heads name: "
             "founder, member and reviews. The relations are Bazel targets that read each other. Each belief carries the "
             "lines it rests on: reviews(ada) rests on F's line and ada's line; X's self-appointment is defeated.")

del f.o[:2]                                   # no header: the README section titles the figure
f.add('<g transform="translate(0,-28)">')     # and move everything up into the header's space

L, R, B = (24, 268), (330, 120), (494, 202)   # columns: lines, relations, beliefs (x, width)
f.colhead(L[0], L[0] + L[1], 48, "lines: who wrote what")
f.colhead(R[0], R[0] + R[1], 48, "relations: targets")
f.colhead(B[0], B[0] + B[1], 48, "beliefs, and what they rest on")

# the lines, as written: (author, line, the relation of its head, drawn as)
LINES = [("genesis", "founder(F)", "founder", "plain"),
         ("genesis", "only the founding names a founder", "founder", "plain"),
         ("genesis", "only the founder appoints", "member", "plain"),
         ("F", "member(ada)", "member", "accent"),
         ("X", "member(X)", "member", "defeated"),
         ("ada", "reviews(?m) if member(?m)", "reviews", "accent")]
ROW0, ROWH = 76, 28
rows = {}
for k, (who, text, rel, kind) in enumerate(LINES):
    y = ROW0 + k * ROWH
    colour = ACC if kind == "accent" else (MUTE if kind == "defeated" else "#111111")
    f.rect(L[0], y, L[1], 22, "none", colour, 1.0, "3 3" if kind == "defeated" else None)
    cls = "ma" if kind == "accent" else ("mm" if kind == "defeated" else "mi")
    f.text(L[0] + 6, y + 15, who, cls)
    f.text(L[0] + 62, y + 15, text, cls)
    rows[k] = (y + 11, rel)
f.text(L[0], ROW0 + 6 * ROWH + 14, "the first three: the genesis, written by init", "mm")
f.text(L[0], ROW0 + 6 * ROWH + 28, "the rest: agents, through put", "mm")

# the relations: one Bazel target each; an arrow is a dependency (what a line's conditions read)
REL_Y = {"founder": 90, "member": 174, "reviews": 230}
boxes = {r: f.box(R[0], y, R[1], 26, r) for r, y in REL_Y.items()}
for a, b in (("founder", "member"), ("member", "reviews")):
    f.arrow(boxes[a].cx, boxes[a].bottom, boxes[b].cx, boxes[b].top)
for k, (y, rel) in rows.items():
    f.line(L[0] + L[1], y, boxes[rel].left, boxes[rel].cy, RULE, 0.75)
f.text(R[0], 282, "deps: what conditions read", "mm")
f.text(R[0], 296, "Bazel derives in dep order", "mm")


# the beliefs, each with the lines it rests on
def belief(y, term, rests, kind="plain"):
    f.text(B[0], y, term, "ma" if kind == "accent" else ("mm" if kind == "defeated" else "mi"))
    f.text(B[0], y + 14, rests, "ma" if kind == "accent" else "mm")


belief(101, "founder(F)", "rests on: genesis's line")
belief(171, "member(ada)", "rests on: F's line")
belief(199, "member(X): defeated", "by \"only the founder appoints\"", "defeated")
belief(241, "reviews(ada)", "rests on: F's line, ada's line", "accent")
for r in boxes:
    f.arrow(boxes[r].right, boxes[r].cy, B[0] - 8, boxes[r].cy, GRA, 0.75)

f.add("</g>")                                 # no caption either: the README text says what the figure shows
f.save(Path(__file__).resolve().parent / "fig1-flow.svg")
