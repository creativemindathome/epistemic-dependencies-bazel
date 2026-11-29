"""tre: the kernel's writer, and the commands around it. Run from inside an organisation's directory.

    ./tre init                                  read the genesis: write its seed lines and AGENTS.md
    ./tre put BY HEAD [--if COND]... --trace WHY      write one line; prints its id, author:relation/id
    ./tre wire                                 after a build: let relations read what newly derived rules need
    ./tre show REL...                           what holds, and what it rests on

A line goes to rel/<relation of its head>/BUILD.bazel; that package depends on the relations its conditions read.
"""
import argparse
import ast
import re
import subprocess
import fcntl
import hashlib
import json
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

def _root():
    """The organisation: the nearest directory, from here upward, that holds a MODULE.bazel and a BUILD.bazel."""
    here = Path.cwd()
    for d in [here, *here.parents]:
        if (d / "MODULE.bazel").exists() and (d / "BUILD.bazel").exists():
            return d
    return here


KERNEL = Path(__file__).resolve().parent
ROOT = _root()
REL = ROOT / "rel"
NAME = re.compile(r"[a-z][a-z0-9_]*")  # a relation is a Bazel package: lowercase letters, digits, underscores


def variables(t):
    return {m for m in re.findall(r'"(\?[^"]*)"', json.dumps(t))}


def check(t):
    if isinstance(t, list):
        return all(check(x) for x in t)
    if isinstance(t, bool) or not isinstance(t, (str, int)):
        raise SystemExit("atoms are strings or integers")
    return True


def load(build):
    if not build.exists():
        return [], []
    calls = [n.value for n in ast.parse(build.read_text()).body
             if isinstance(n, ast.Expr) and getattr(n.value.func, "id", "") == "relation"]
    if not calls:
        return [], []
    kw = {k.arg: ast.literal_eval(k.value) for k in calls[0].keywords}
    return kw.get("clauses", []), kw.get("deps", [])


# ---- relations: one name each, rel/<name> ---------------------------------------------------------------------
def path(key):
    return REL / key


def label(key):
    return f"//rel/{key}:{key}"


def key_of(lbl):
    return lbl.split(":")[0].removeprefix("//rel/")


def save(key, clauses, deps):
    d = path(key)
    d.mkdir(parents=True, exist_ok=True)
    body = ",\n        ".join(json.dumps(x, ensure_ascii=False) for x in clauses)
    (d / "BUILD.bazel").write_text(
        f'load("@tre//:tre.bzl", "relation")\n\nrelation(\n    name = {json.dumps(key)},\n'
        f'    clauses = [\n        {body}\n    ],\n    deps = {json.dumps(sorted(deps), ensure_ascii=False)},\n'
        f'    visibility = ["//visibility:public"],\n)\n')


def reaches(start, goal):
    seen, todo = set(), [start]
    while todo:
        k = todo.pop()
        if k == goal:
            return True
        if k not in seen:
            seen.add(k)
            todo += [key_of(x) for x in load(path(k) / "BUILD.bazel")[1]]
    return False


def keys():
    return [b.parent.name for b in sorted(REL.glob("*/BUILD.bazel"))]


def index():
    """rel/BUILD.bazel: one status target over every relation."""
    ks = json.dumps([label(k) for k in keys()], ensure_ascii=False)
    (REL / "BUILD.bazel").write_text(f'load("@tre//:tre.bzl", "status")\n\nstatus(name = "status", relations = {ks})\n')


@contextmanager
def lock():
    """One writer at a time: a line touches its relation, maybe new relations, and the index together."""
    REL.mkdir(exist_ok=True)
    with open(REL / ".lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def write_line(by, head, conds, trace):
    with lock():
        return _write(by, head, conds, trace)


def about(t):
    """The relation a term is about: through not, unless and line. A variable if the term leaves it open."""
    while isinstance(t, list) and len(t) == 2 and t[0] in ("not", "unless") and isinstance(t[1], list):
        t = t[1]
    return t[1] if t[0] == "line" and len(t) > 1 else t[0]


def named(r, what):
    """A relation is one name, rel/<name>: lowercase letters, digits and _."""
    if not (isinstance(r, str) and NAME.fullmatch(r)):
        raise SystemExit(f"{what} {r!r} is not a relation: a relation is one name, in lowercase letters, digits and _")
    return r


def reads_of(body, home):
    """The relations a list of conditions reads. A search (`unless`) may not look at the relation being concluded."""
    out = set()
    for c in body:
        if not isinstance(c, list) or not c or c[0] == "neq":
            continue
        r = about(c)
        if isinstance(r, str) and not r.startswith("?"):
            if c[0] == "unless" and r == home:
                raise SystemExit(f"{home} cannot search itself with unless: the search needs a finished relation")
            out.add(named(r, "a condition's relation"))
    return out - {home}


def bound(head, body, what):
    pos = [c for c in body if not (isinstance(c, list) and c and c[0] in ("neq", "unless"))]
    loose = variables(head) - variables(pos)
    if loose:
        raise SystemExit(f"{what}: no condition binds {', '.join(sorted(loose))}")


def _write(by, head, conds, trace):
    if not by or not trace.strip():
        raise SystemExit("every line needs an author and a trace")
    check(head)
    check(conds)
    if not isinstance(head, list) or not head or not isinstance(about(head), str) or about(head).startswith("?"):
        raise SystemExit("a head names its relation")
    home = named(about(head), "the head's relation")
    if head[0] == "rule":  # ["rule", NAME, HEAD, BODY]: a quoted clause, applied in every relation
        if len(head) != 4 or not conds and not (isinstance(head[2], list) and isinstance(head[3], list)):
            raise SystemExit('a rule is ["rule", NAME, HEAD, [COND, ...]]')
        if conds:  # a derived rule: the relations that decide the rules cannot themselves run under them
            bound(head[:2], conds, "a derived rule")
            reads = reads_of(conds, "rule")
            todo, seen = list(reads), set()
            while todo:
                x = todo.pop()
                if x not in seen:
                    seen.add(x)
                    clauses, deps = load(path(x) / "BUILD.bazel")
                    save(x, clauses, set(deps) - {label("rule")})
                    todo += [key_of(d) for d in deps if key_of(d) != "rule"]
            return _store(by, "rule", head, conds, trace, reads)
        bound(head[2], head[3], "a rule")
        lid = _store(by, "rule", head, [], trace, set())
        h = about(head[2])
        if isinstance(h, str) and not h.startswith("?") and h != "rule":
            wire(named(h, "a rule's head"), reads_of(head[3], h))
            index()
        return lid
    if conds:
        bound(head, conds, "a clause")
    inner = head[1] if head[0] == "not" else head
    if inner[0] == "line" and isinstance(inner[2], str) and not inner[2].startswith("?") and \
       inner[2].split(":", 1)[-1].rsplit("/", 1)[0] != home:
        raise SystemExit(f"line {inner[2]!r} is not a line of {home} (ids read author:relation/id)")
    return _store(by, home, head, conds, trace, reads_of(conds, home))


def wire(head, body):
    """The relation a rule concludes reads `rule` and what the rule reads, as if an agent had written the clause."""
    for b in body:
        if reaches(b, head):
            raise SystemExit(f"{head} would depend on itself through {b}: the graph must stay acyclic")
        if not (path(b) / "BUILD.bazel").exists():
            save(b, [], [] if reaches("rule", b) else [label("rule")])
    clauses, deps = load(path(head) / "BUILD.bazel")
    save(head, clauses, set(deps) | {label(b) for b in body} | (set() if reaches("rule", head) else {label("rule")}))


def wire_rules():
    """Derived rules are known only after a build: wire the relations they conclude to what they read."""
    f = ROOT / "bazel-bin/rel/rule/rule.json"
    for t in json.loads(f.read_text()) if f.exists() else []:
        r = t["term"]
        if r[0] == "rule" and len(r) == 4 and t["supports"]:
            h = about(r[2])
            if isinstance(h, str) and not h.startswith("?") and h != "rule":
                body = reads_of(r[3], h)
                wire(h, body)
                print(f"wired {h} to read {sorted(body)} for rule {r[1]}")
    index()


def _store(by, home, head, conds, trace, reads):
    reads = set(reads)
    if home != "rule" and not reaches("rule", home):
        reads.add("rule")  # every relation reads the rules in force
        if not (path("rule") / "BUILD.bazel").exists():
            save("rule", [], [])
    reads.discard(home)
    for x in reads:
        if reaches(x, home):
            raise SystemExit(f"{home} would depend on itself through {x}: the graph must stay acyclic")
        if not (path(x) / "BUILD.bazel").exists():
            save(x, [], [])  # a relation exists once something reads it
    cid = hashlib.sha256(json.dumps([head, conds], separators=(",", ":")).encode()).hexdigest()[:12]
    clauses, deps = load(path(home) / "BUILD.bazel")
    if any(json.loads(c)["id"] == cid and json.loads(c)["by"] == by for c in clauses):
        return f"{by}:{home}/{cid}"  # the same clause by the same author: already there
    at = datetime.now(timezone.utc).isoformat(timespec="microseconds")  # when it was written: what --as_of reads
    clauses.append(json.dumps({"id": cid, "by": by, "head": head, "if": conds, "trace": trace, "at": at},
                              ensure_ascii=False))
    save(home, clauses, set(deps) | {label(x) for x in reads})
    index()
    return f"{by}:{home}/{cid}"  # the line's id: what supports print, and what an attack names


# ---- the commands around the writer: init and show ------------------------------------------------------------
def genesis():
    """The built genesis: bazel-bin/genesis.json."""
    r = subprocess.run(["bazelisk", "build", "//:genesis"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr[-2000:])
    return json.loads((ROOT / "bazel-bin/genesis.json").read_text())


def init():
    """Write the genesis's seed lines (as author `genesis`), its AGENTS.md, and ./tre."""
    g = genesis()
    REL.mkdir(exist_ok=True)
    (ROOT / "AGENTS.md").write_text((ROOT / "bazel-bin/AGENTS.md").read_text())
    tre = ROOT / "tre"
    tre.write_text(f'#!/bin/bash\n# the kernel\'s writer, for this organisation\nexec python3 "{KERNEL}/tre.py" "$@"\n')
    tre.chmod(0o755)
    for x in g["seed"]:
        _write("genesis", x["head"], x["if"], x["trace"])
    print(f"{len(g['seed'])} seed lines")


def show(rels):
    """What holds in each relation, and the lines it rests on (the first support; `not X` means X does not count)."""
    r = subprocess.run(["bazelisk", "build", "//rel/..."], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:  # never print the last build's results as if they were this one's
        raise SystemExit("the build failed:\n" + "\n".join(x for x in r.stderr.splitlines() if "ERROR" in x or "Error" in x))

    def who(x):
        a, r = x.lstrip("~").split(":")
        return ("not " if x.startswith("~") else "") + f"{a}'s {r.split('/')[0]} line"
    for r in rels:
        f = ROOT / "bazel-bin/rel" / r / f"{r}.json"
        print(f"== {r}")
        for t in json.loads(f.read_text()) if f.exists() else []:
            term = t["term"]
            if term[0] == "not":
                continue
            why = "; ".join(sorted({who(x) for x in t["supports"][0]})) if t["supports"] else ""
            if term[0] == "line":
                print(f"   line by {term[2].split(':')[0]} {term[3]}  <- {why}")
            elif term[0] != "unwired":
                print(f"   {json.dumps(term[1:], ensure_ascii=False)}{' (UNDECIDED)' if t.get('undecided') else ''}  <- {why}")


def main():
    if sys.argv[1:2] == ["init"]:
        with lock():
            return init()
    if sys.argv[1:2] == ["show"]:
        return show(sys.argv[2:])
    if sys.argv[1:2] == ["wire"]:
        with lock():
            return wire_rules()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["put"])
    ap.add_argument("by")
    ap.add_argument("head")
    ap.add_argument("--if", dest="conds", action="append", default=[])
    ap.add_argument("--trace", required=True)
    a = ap.parse_args()
    print(write_line(a.by, json.loads(a.head), [json.loads(c) for c in a.conds], a.trace))


if __name__ == "__main__":
    sys.exit(main())
