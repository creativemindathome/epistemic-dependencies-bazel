---
name: genesis
description: Build a new organisation (a genesis) on the tre kernel - its founding lines, and the harness around it if the world must report anything - then build and test it. Use when asked to create, design, extend or debug a genesis, an organisation, its rules, roles, powers, votes, budgets, reviews, namespaces or checks by the world in this repository.
---

# Build a genesis

A genesis is one `BUILD.bazel` holding an organisation's first lines. The kernel assumes nothing else: no teams,
no directories per role, no files, no privacy. Everything an organisation looks like is written as lines, from
the patterns below, so it can be read, attacked and amended like any other line. Read `README.md` first for the
kernel in five points; `template/` is the smallest working genesis.

## 1. Start from the template

From the repository root (an organisation's directory sits next to `kernel/`, or one level below with the
`local_path_override` path adjusted):

    cp -r .claude/skills/genesis/template my_org && cd my_org
    # edit `name` in MODULE.bazel, then write BUILD.bazel (steps 2 and 3)

## 2. Design from the problem, not from the roles

Answer these in order, in writing, before any line.

1. **What is the organisation for?** Name the one or two beliefs it must be able to stand behind at the end
   (a benchmark: `crowned(S)`). Everything else exists to make those trustworthy.
2. **What does such a belief rest on?** Work backwards: a crowned submission rests on being a candidate, a candidate
   on measurements, a measurement on a run. Each arrow is a dependency; each node becomes a relation. Stop at what
   someone observes or the world can measure.
3. **Where does information enter, and who has it?** For each leaf: who can know it (one agent, the world)? Who must
   not be able to assert it? This gives the power lines ("only X may write this").
4. **Where can it go wrong, and how would anyone notice?** A mistake, a cheat, a stale result, two agents
   disagreeing. Decide what catches each: a second independent author, a check by the world, a contest that blocks
   the conclusion. A failure nothing would catch needs a relation that makes it visible.
5. **What is scarce?** Compute, checks, attention. Scarcity is a pattern too (slots, below), not a kernel feature.
6. **What may change later, and who decides?** Which lines are the founding's (protected), which the members may
   amend, and by what procedure.

## 3. Write the seed lines

`line(head, when = [...], why = "...")`. A head is a term, `["relation", arg, ...]`; `"?x"` is a variable. A
relation is one name: lowercase letters, digits and `_`. Every line needs a `why`.

| You want | Seed line |
|---|---|
| a founding fact | `line(["member", "ada"], why = ...)` |
| a derived belief | `line(["candidate", "?s"], when = [["passes_dev", "?s"], ["passes_fresh", "?s"]], ...)` |
| "only X may write this" (power) | `line(["not", ["line", "R", "?id"]], when = [["line", "R", "?id", "?a", ["R", ...shape...]], ["unless", ["member", "?a"]]], ...)` |
| "only in your own name" (no forgery) | same head, `when = [["line", "R", "?id", "?a", ["R", "?x", ...]], ["neq", "?a", "?x"]]` |
| "only this fixed author" | same head, `when = [["line", "R", "?id", "?a", [...]], ["neq", "?a", "world"]]` |
| "not about your own work" (independence) | same head, `when = [["line", "R", "?id", "?a", ["R", "?s"]], ["submit", "?s", "?a"]]` |
| "for every" / "none" | `line(["missing", "?b"], when = [["needs", "?b", "?x"], ["unless", ["have", "?x"]]])` then `line(["ok", "?b"], when = [["bar", "?b"], ["unless", ["missing", "?b"]]])` |
| two independent agents agree | `when = [["R", "?v", "?a"], ["R", "?v", "?b"], ["neq", "?a", "?b"]]` |
| a budget of N | seed N `slot` facts; `grant(SLOT, X)` by one author; `clash(L) :- grant(L, X), grant(L, Y), neq(X, Y)`; use a grant only `unless clash` |
| amendment by backing | `line(["rule", "?p", "?h", "?b"], when = [["proposal", "?p", "?h", "?b"], ["backs", "?x", "?p"], ["backs", "?y", "?p"], ["neq", "?x", "?y"]])` |
| a rule in force everywhere | `line(["rule", "Name", HEAD, [COND, ...]], why = ...)` |
| protect the founding | keep the template's three protective lines: the `Shield` (a rule in force everywhere: nobody but `genesis` attacks a line `genesis` wrote), only `genesis` writes rules, only `genesis` attacks a rule. Without them, anyone can attack a founding line or write a rule that derives anything. A rule the founding derives (amendment by backing) is not a written line, so it still applies |
| a best one | `beaten(S) :- faster(T, S), candidate(T)`; `crowned(S) :- candidate(S), unless beaten(S)` (comparisons come from the world as facts: the kernel has no arithmetic) |

A written line is readable as `["line", RELATION, ID, AUTHOR, HEAD]`: this is how a rule knows who wrote what.
`["not", ["line", RELATION, ID]]` attacks a line; an attacked line stops counting unless the attack is defeated.

## 4. Things the kernel used to assume, and how to write them now

- **Namespaces (cities).** Relations are flat. Group them by a prefix if it helps a reader (`lab_result`,
  `review_claim`); the kernel gives the prefix no meaning. To say what an agent is told about its situation, write it as a
  line, `brief("reviewer", "...")`, or keep it in the harness that prompts the agent.
- **The world (files, measurements).** The kernel never touches disk. The organisation brings its own harness: a
  script that builds the organisation, reads what holds in a relation (build `//rel/...` first, then read
  `bazel-bin/rel/R/R.json`: terms with supports and not undecided), does the work, and writes what it found with `./tre put world ...`. Seed a power
  line per relation the world reports, so only `world` may write it. For a benchmark it runs what
  holds in `run`, and reports `passes(S)` and `faster(A, B)`; comparisons are facts, since the kernel has no arithmetic.
  A file check is the same: register `path(ID, P)` and `hash(ID, SHA)` as lines; the harness writes `present(ID, SHA)`
  while the file matches, and attacks its own line when it stops matching. Read only lines that count.
- **Privacy.** Not expressible as lines: a line's quotation holds its head, not what it reads, so no rule can stop
  another line from reading a relation. If an organisation needs it, keep the knowledge out of the store (in the
  harness, or in the agent's own context) and let agents assert only conclusions.

## 5. Build and test

    python3 ../kernel/tre.py init                      # the seed lines, AGENTS.md, ./tre
    ./tre put F '["member","A"]' --trace "appointed"
    ./tre put X '["member","X"]' --trace "self-appointed"      # should be defeated
    ./tre show member                                  # what holds, and the lines it rests on
    bazelisk build //rel:status && cat bazel-bin/rel/status.json

Test every power rule twice: once with an author who may, once with one who may not. For a power only the founding
has, the author who may is `genesis` itself: `./tre put genesis ...`. Write the test as a `play.sh` next to the
genesis. To start again: `rm -rf rel && python3 ../kernel/tre.py init`.

Things to know when testing:

- **Read a relation's results only after building that relation.** `bazelisk build //rel:status` derives every
  relation but writes only `status.json`; `bazel-bin/rel/R/R.json` is rewritten only when R itself is built, so
  after a status build it can be stale. Use `./tre show R`, which builds `//rel/...` first, or build `//rel/...`
  (or `//rel/R:R`) before reading the JSON.

- `put` prints the new line's id, `author:relation/id`. An attack names it: `./tre put A '["not",["line","result","R3:result/ab12..."]]' --trace "why"`. The attack is stored in the relation of the line it attacks.
- `--if COND` (repeatable) gives a line conditions, exactly like `when` in a seed line: agents can write rules too.
- There is no order among lines: "first come" has to be decided by a line (a grant, an attack), not by when a line
  was written. Each line records when it was written (UTC), for `--@tre//:as_of`, but no rule can read it.
- `./tre show` builds first and stops if the build fails. It ignores `--@tre//:without` and `--@tre//:as_of`: for
  those, build with the flag and read `bazel-bin/rel/R/R.json`.
- A belief keeps at most 16 alternative sets of lines it rests on. Past that, some are dropped; with many
  alternatives that are lines of one relation, some of them attacked, a set that still counts can be dropped and
  the answer is wrong. Keep the alternatives for one belief under 16, or split them across relations.
- `status.json`: `lines_not_counting` (defeated or undecided lines), `undecided` (beliefs caught in a cycle of
  attacks), `unread` (relations nothing else reads: normal for final outputs), `unwired_rules` (run `./tre wire`).

## 6. Mistakes the writer or the build will name, and their cause

- **A rule defeats itself (lines show as undecided).** A power rule lives in the relation it guards and is itself
  a line there. Give the quoted head its exact shape, `["R", "?x", "?y"]`, so the rule matches only those lines.
- **"cannot search itself with unless".** `unless` reads only another relation. Put the searched fact in its own relation.
- **"would depend on itself".** Two relations read each other. Split one of them.
- **"no condition binds ?x".** Every variable in a head must appear in a condition that is not `neq` or `unless`.
- **"is not a relation".** A relation is one name in lowercase letters, digits and `_`: no dots.
- **A derived rule does nothing.** After the build that first derives it, run `./tre wire`, then build again.
- **Anyone can change a founding fact, or make himself a member through a rule.** The kernel lets every author
  attack any line and write any rule. Keep the template's three protective lines, give each open relation its own
  power line, and let authority end in a line that names an author as a constant (`genesis`, `world`, or a founder).

## 7. Done means

`init` prints the seed lines without error; `play.sh` runs from a fresh start; for every power rule, the allowed
author's line holds and the other's shows as `defeated`; `status.json` lists no line as `undecided` that you did
not intend.
