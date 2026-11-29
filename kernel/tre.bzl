"""The kernel: epistemic dependencies in Bazel. Nothing here knows about any organisation.

A line is a clause with an author. A relation is a target holding the lines that conclude in it, and it depends on the
relations its lines read. Every belief carries its value: a polynomial over lines (see "the kernel" below).

    relation(name, clauses, deps)          one relation; written only by `tre.py put`
    status(name, relations)                contradictions, lines that do not count, undecided beliefs, unread
                                           relations, unwired rules

Two flags pick the state an observer asks about:
    --@tre//:without=LINE     a line as if never written (author:relation/id, as supports print it; a bare id
                              switches that clause off for every author)
    --@tre//:as_of=TIME       only the lines written up to TIME, in UTC as lines record it
                              (2026-11-29T21:42:13+00:00); compared as text

An organisation is its first lines, a genesis (genesis.bzl), and lives in its own directory.
"""

RelInfo = provider(fields = ["tuples", "raw", "nu", "sign"])  # tuples: [{"term", "supports": [[line, ...], ...]}]

# ---- derivation ---------------------------------------------------------------------------------------------

def _match(p, t, b):
    """Bindings extending b, or None. Iterative: Starlark has no recursion."""
    b = dict(b)
    stack = [(p, t)]
    for _ in range(100000):
        if not stack:
            return b
        p, t = stack.pop()
        if type(p) == "string" and p.startswith("?"):
            if p in b and b[p] != t:
                return None
            b[p] = t
        elif type(p) == "list":
            if type(t) != "list" or len(p) != len(t):
                return None
            stack.extend(zip(p, t))
        elif p != t:
            return None
    fail("term too large")

def _subst(t, b):
    """Replace each variable once, in one pass: a value that itself holds variables (a quoted rule) is not rescanned."""
    parts = json.encode(t).split('"?')
    out = [parts[0]]
    for p in parts[1:]:
        if out[-1].endswith("\\"):  # an escaped quote inside a string, not a variable
            out.append('"?' + p)
            continue
        i = p.find('"')
        name = "?" + p[:i]
        out.append((json.encode(b[name]) if name in b else json.encode(name)) + p[i + 1:])
    return json.decode("".join(out))

def _vars(t):
    return {"?" + p[:p.find('"')]: 1 for p in json.encode(t).split('"?')[1:]}

# ---- the kernel ---------------------------------------------------------------------------------------------------
# A belief is a polynomial over lines: a sum (⊕) of products (⊗) of line tokens, kept minimal. That is all a value
# is, and ⊗ and ⊕ are the only operations on values; they are frozen.
#
#   dual        every token x has a dual ~x, "line x does not count". The dual of a polynomial swaps ⊕ with ⊗ and
#               each token with its dual (De Morgan); x ⊗ ~x = 0. `unless T` is the dual of T's polynomial, so a
#               "no" carries its why like a "yes" does.
#   evaluation  one least fixpoint: unify each condition with what is derived, ⊗ within a clause, ⊕ across clauses.
#               Every polynomial is computed once; only the cap on monomials (below) looks at which lines count.
#   quotation   lines are terms, ["line", REL, ID], and rules are tuples of the relation `rule`, applied as clauses.
#   valuation   a valuation of the tokens, defined by the polynomials themselves: a line counts unless the
#               polynomial of ["not", ["line", REL, ID]] holds. Its least solution (in, out, or undecided on a
#               cycle) is the society's present state; applying it to a polynomial gives the belief's value.
#
# Supersession, repeal, appeal, closure, "for every", amendment and every authority over them are lines.

_MAX_SUPPORTS = 16  # monomials kept per tuple; beyond this, further alternatives are dropped (stated in the genesis skill)

def _one(line):
    return [[line]] if line else [[]]

def _neg(l):
    return l[1:] if l.startswith("~") else "~" + l

def _subset(a, b):
    return not [x for x in a if x not in b]

def _plus(a, b, nu = None, cap = _MAX_SUPPORTS):
    """a ⊕ b: every monomial of either, keeping only the minimal ones. Returns (value, whether a grew).
    At the cap, a monomial that can still count replaces one already known not to. Lines of the relation being
    derived are not decided yet at that point, so with many alternatives in one relation the cap can drop one that
    counts."""
    out, grew = list(a), False
    for s in b:
        if [1 for o in out if _subset(o, s)]:
            continue
        out = [o for o in out if not _subset(s, o)]
        if len(out) >= cap:
            dead = [o for o in out if nu != None and _mono(o, nu) == 0]
            if not dead or _mono(s, nu) == 0:
                continue
            out.remove(dead[0])
        out.append(s)
        grew = True
    return out, grew

def _times(a, b, nu = None, cap = _MAX_SUPPORTS):
    """a ⊗ b: one monomial from each, united; a monomial holding x and ~x is 0."""
    out = []
    for s1 in a:
        for s2 in b:
            u = {x: 1 for x in s1 + s2}
            if not [1 for x in u if _neg(x) in u]:
                out, _ = _plus(out, [sorted(u.keys())], nu, cap)
    return out

def _dual(v, nu):
    """De Morgan: the polynomial that holds exactly when v does not. v belongs to a finished relation, so every
    token in it is already decided: only the tokens that do not count can be reasons for the "no", and the
    product is taken in full (no cap), so the "no" is exact."""
    out = [[]]
    for s in v:
        out = _times(out, [[_neg(l)] for l in s if _mono([l], nu) != 2], None, 1000000)
    return out

def _mono(s, nu):
    """A monomial under a valuation: 2 counts, 1 undecided, 0 does not. A token not listed counts."""
    m = 2
    for l in s:
        x = nu.get(l[1:], 2) if l.startswith("~") else nu.get(l, 2)
        m = min(m, 2 - x if l.startswith("~") else x)
    return m

def _val(v, nu):
    return max([0] + [_mono(s, nu) for s in v])

def _home(t):
    """The relation a term is about: through not(...) and line(...)."""
    for _ in range(4):
        if type(t) != "list" or not t:
            return None
        if t[0] == "line":
            return t[1] if len(t) > 1 else None
        if t[0] == "not" and len(t) == 2:
            t = t[1]
            continue
        return t[0]
    return None

def _kind(x):
    return x[0] if type(x) == "list" and x and x[0] in ("neq", "unless") else "pos"

def _reads(body):
    return [_home(x[1] if _kind(x) == "unless" else x) for x in body if _kind(x) != "neq"]

def _fix(me, live, known, nu):
    """evaluation: the least fixpoint of the live clauses over what is given."""
    for round in range(101):  # bounded: Starlark has no while
        if round == 100:
            fail("%s did not reach a fixpoint in 100 rounds" % me)
        heads = {}
        for e in known.values():
            heads.setdefault(e["t"][0] if type(e["t"][0]) == "string" else None, []).append(e)
        new = 0
        for c in live:
            rows = [({}, c["val"])]
            for p in [x for x in c["if"] if _kind(x) == "pos"]:
                fixed = type(p) == "list" and type(p[0]) == "string" and not p[0].startswith("?")
                pool = heads.get(p[0], []) if fixed else known.values()
                rows = [(m, w) for m, w in [(m, _times(v, e["v"], nu)) for b, v in rows for e, m in
                                            [(e, _match(p, e["t"], b)) for e in pool] if m != None] if w]
            for x in [x for x in c["if"] if _kind(x) == "unless"]:
                nr = []
                for b, v in rows:
                    q, d = _subst(x[1], b), [[]]
                    for e in heads.get(q[0], []):
                        if _match(q, e["t"], {}) != None:
                            d = _times(d, _dual(e["v"], nu), None, 1000000)
                    w = _times(v, d, nu)
                    if w:
                        nr.append((b, w))
                rows = nr
            for b, v in rows:
                if [1 for x in c["if"] if _kind(x) == "neq" and _subst(x[1], b) == _subst(x[2], b)]:
                    continue
                out = _subst(c["head"], b)
                e = known.setdefault(json.encode(out), {"t": out, "v": []})
                e["v"], grew = _plus(e["v"], v, nu)
                new += 1 if grew else 0
        if not new:
            return known
    return known

def _derive(me, clauses, given, nu_up, deps, off, as_of):
    known = {}
    for g in given:
        e = known.setdefault(json.encode(g["term"]), {"t": g["term"], "v": []})
        e["v"], _ = _plus(e["v"], g["supports"])
    own = [dict(c, val = _one(c["line"])) for c in clauses
           if not (c["line"] in off or c["id"] in off or (as_of and c.get("at", "") > as_of))]
    for c in own:  # quotation, in full: a written line is a term that shows who wrote it and what it says.
        t = ["line", me, c["line"], c["by"], c["head"]]  # That it was written holds on its own, whatever becomes of it.
        known[json.encode(t)] = {"t": t, "v": [[]]}
    live, unwired = list(own), []
    for e in known.values():  # quotation: a tuple of `rule` is a clause, resting on whatever the tuple rests on
        t = e["t"]
        h = _home(t[2]) if t[0] == "rule" and len(t) == 4 else None
        if type(h) != "string" or not e["v"] or type(t[3]) != "list" or not (h == me or h.startswith("?")):
            continue  # not a rule, or a rule that concludes in another relation
        body = [x for x in t[3] if type(x) == "list" and x]
        bound = {}
        for x in body:
            if _kind(x) == "pos":
                bound.update(_vars(x))
        if [1 for v in _vars(t[2]) if v not in bound] or [1 for x in body if _kind(x) == "unless" and _home(x[1]) == me]:
            continue  # unsafe: a head variable nothing binds, or a search of the relation being derived
        missing = [r for r in _reads(body) if r and not r.startswith("?") and r != me and r not in deps]
        if missing:
            unwired.append([t[1], missing])  # the build graph does not yet let this relation read what the rule reads
            continue
        live.append({"head": t[2], "if": body, "val": e["v"]})
    known = _fix(me, live, known, nu_up)

    # the valuation: which of my lines count. From everything undecided, a line is out once an attack on it holds
    # and in once every attack fails; what never settles (a cycle of attacks) stays undecided.
    nu = dict(nu_up)
    mine_lines = [c["line"] for c in own]
    attack = {x: known.get(json.encode(["not", ["line", me, x]]), {"v": []})["v"] for x in mine_lines}
    for x in mine_lines:
        nu[x] = 1
    for _ in range(len(mine_lines) + 2):
        moved = False
        for x in mine_lines:
            if nu[x] == 1:
                a = _val(attack[x], nu)
                if a != 1:
                    nu[x] = 2 - a
                    moved = True
        if not moved:
            break
    for x in mine_lines:
        if nu[x] == 2:
            nu.pop(x)  # a token not listed counts

    raw, view = [], []
    for e in known.values():
        if _home(e["t"]) != me or e["t"][0] == "rule" and me != "rule":
            continue
        raw.append({"term": e["t"], "supports": e["v"]})
        if e["t"][0] == "line" and len(e["t"]) == 5:
            continue  # the record of writing: read by rules, not listed among what holds
        val = _val(e["v"], nu)
        if val == 2:
            view.append({"term": e["t"], "supports": [s for s in e["v"] if _mono(s, nu) == 2]})
        elif val == 1:
            view.append({"term": e["t"], "supports": [], "undecided": True, "pending": [s for s in e["v"] if _mono(s, nu) == 1]})
    for x in mine_lines:
        if x in nu:
            view.append({"term": ["line", me, x, "undecided" if nu[x] == 1 else "defeated"],
                         "supports": [s for s in attack[x] if _mono(s, nu) == 2]})
    for name, missing in unwired:
        view.append({"term": ["unwired", me, name, missing], "supports": []})
    return raw, view, nu

def _relation_impl(ctx):
    me = ctx.attr.name
    clauses = [json.decode(c) for c in ctx.attr.clauses]
    for c in clauses:  # a line's identity, as supports and --without name it: author:relation/id
        c["line"] = "%s:%s/%s" % (c["by"], me, c["id"])
    given = [t for d in ctx.attr.deps for t in d[RelInfo].raw]
    nu_up = {}
    for d in ctx.attr.deps:
        nu_up.update(d[RelInfo].nu)
    off, as_of = ctx.attr._without[_Flag].value, ctx.attr._as_of[_Flag].value
    raw, tuples, nu = _derive(me, clauses, given, nu_up, [d[RelInfo].sign["name"] for d in ctx.attr.deps], off, as_of)
    sign = {"name": me, "reads": [d[RelInfo].sign["name"] for d in ctx.attr.deps]}
    out = ctx.actions.declare_file(ctx.label.name + ".json")
    ctx.actions.write(out, json.encode(sorted(tuples, key = lambda t: json.encode(t["term"]))))
    return [RelInfo(tuples = tuples, raw = raw, nu = nu, sign = sign), DefaultInfo(files = depset([out]))]

relation = rule(_relation_impl, attrs = {
    "clauses": attr.string_list(doc = 'JSON {"id", "by", "head", "if", "trace"}; written by tre.py put'),
    "deps": attr.label_list(providers = [RelInfo], doc = "the relations this relation's clauses read"),
    "_without": attr.label(default = Label("//:without")),
    "_as_of": attr.label(default = Label("//:as_of")),
})

# ---- flags: which state you are asking about ------------------------------------------------------------------

_Flag = provider(fields = ["value"])

def _flag_impl(ctx):
    return [_Flag(value = ctx.build_setting_value)]

without_flag = rule(_flag_impl, build_setting = config.string(flag = True, allow_multiple = True))
as_of_flag = rule(_flag_impl, build_setting = config.string(flag = True))

# ---- status: where the society has gaps, computed from the relations alone -------------------------------------

def _status_impl(ctx):
    rels = {r[RelInfo].sign["name"]: r[RelInfo] for r in ctx.attr.relations}
    read = {x: 1 for i in rels.values() for x in i.sign["reads"]}
    contra = {}  # a contradiction is read off the values: a tuple and its negation both hold
    for i in rels.values():
        pos = {json.encode(t["term"]): t for t in i.tuples if t["supports"]}
        for t in i.tuples:
            if t["term"][0] == "not" and len(t["term"]) == 2 and t["supports"] and json.encode(t["term"][1]) in pos:
                sup = sorted({x: 1 for x in pos[json.encode(t["term"][1])]["supports"][0] + t["supports"][0]}.keys())
                contra[json.encode(sup)] = sup
    every = [t for i in rels.values() for t in i.tuples]
    out = ctx.actions.declare_file(ctx.label.name + ".json")
    ctx.actions.write(out, json.encode_indent({
        "relations": len(rels),
        "contradictions": contra.values(),
        "lines_not_counting": [t["term"][1:] for t in every if t["term"][0] == "line" and len(t["term"]) == 4],
        "undecided": [t["term"] for t in every if t.get("undecided")],
        "unwired_rules": [t["term"][1:] for t in every if t["term"][0] == "unwired"],
        "unread": sorted([n for n in rels if n not in read]),
    }))
    return [DefaultInfo(files = depset([out]))]

status = rule(_status_impl, attrs = {"relations": attr.label_list(providers = [RelInfo])})

# ---- how to write and read: the same in every organisation, so it is stated once, here ---------------------------

def mechanics():
    return "\n".join([
        "## How to write and read",
        "",
        "    ./tre put YOU HEAD [--if COND]... --trace \"source; what would change my mind\"",
        "    ./tre show RELATION ...            what holds, and the lines it rests on",
        "    bazelisk build //rel:status        contradictions, lines that do not count, what is undecided",
        "",
        "A term is a JSON array, relation first. A relation is one name: lowercase letters, digits and _. Atoms are strings or integers;",
        "\"?x\" is a variable bound by a condition. `[\"neq\", A, B]` holds when A and B differ.",
        "`[\"not\", TERM]` is the claim that TERM is false: write it as a head to contest TERM, read it as a condition.",
        "`[\"unless\", TERM]` holds when nothing for TERM holds in another relation; its support names what would overturn it.",
        "Every written line is the tuple `[\"line\", RELATION, ID, AUTHOR, HEAD]`: who wrote what, as `put` was told.",
        "The head `[\"not\", [\"line\", RELATION, ID]]` attacks a line: a line counts unless an attack on it counts.",
        "To change a line, write the new one and attack the old. Nothing is ever overwritten.",
        "`[\"rule\", NAME, HEAD, [COND, ...]]` is a rule applied in the relation HEAD names (in every relation if that is a variable); it can be attacked like any line.",
    ])
