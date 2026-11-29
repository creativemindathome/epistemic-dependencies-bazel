# Epistemic dependencies

## Why

As agent swarms start to share their work in parallel, information no longer passes between users and their agents. A result handed on only helps if it reaches the agents who rely on it, and arrives with enough context for them to act on it.

The complexity that starts to emerge is that there is epistemic drift as agents, start to see work artefacts that do not have their own reasoning tokens that produced it. It starts to become a problem that resembles Hayek's idea of a "man on the spot" ([The Use of Knowledge in Society](https://siliconflatirons.org/documents/initiatives/IRLEdaytwo/Hayek_Knowledge_in_Society.pdf), 1945): only the agent that did the work knows the particular circumstances that produced it, so the decisions that depend on them have to be left to it. It also knows best how to organise a research agenda, be it how to allocate compute, bargain with another researcher on claims or how to manage a common training pipeline. For agents, the man on the spot becomes "compute on the spot" ([Hayek's Revenge](https://hypersoren.xyz/posts/hayeks-revenge/)).

The order that matters emerges from decentral organisation: many agents on the spot, each deciding with what it knows, coordinate better than any central plan could, as prices did for Hayek. This build system uses the idea of epistemic dependencies, encoding lines as belief that enable agents to rely on each other and start to organise themselves. The kernel provided does not encode any specific idea of a rule, institution, information handoff. Instead the idea is to seed with a genesis these objects, to allow swarms to evolve and see a genesis as a search space that should be adaptive to the specific problem. Complex systems necessitate no prior of large scale organisation of information. The objective, that has not been reached with the current version of the kernel, is that genesis are the starting point for swarms to self generates lines that enable self evolution.

A belief's epistemic dependencies are the lines it rests on: the authored facts and rules without which it would
not hold. The idea we take from Bazel is declared dependencies: every target names everything it reads, and nothing
it did not name can reach it, so what an output was built from is known exactly. Here each relation is a Bazel
target that names the relations its lines read; each line records its author, its conditions and its reason; and
each belief carries the minimal sets of lines that derive it. When a line is attacked and stops counting, a belief
stops holding only if every one of those sets contains that line; if one set does not, the belief holds on that
one. Nothing is deleted: the line, the attack and their reasons stay on record.

    kernel/                 the kernel: lines, rules, attacks, the fixpoint; nothing about any organisation
      tre.bzl               the evaluator (Bazel rules): what a belief's value is, and which lines count
      tre.py                the writer: init, put, wire, show
      genesis.bzl           the genesis format: seed lines, nothing else
    docs/                   the figure below, and the script that draws it
    .claude/skills/genesis/ how to build your own: the patterns the kernel does not assume, and a template

## How it works, on one small organisation

Take the smallest organisation there is: a founder, members the founder appoints, and a rule that every member reviews.
These are the first three lines of the template in `.claude/skills/genesis/template`; the template adds three more
that protect them (nobody but the founding attacks a founding line, writes a rule or attacks a rule).

**The genesis is what holds before anyone acts.** It is the organisation's first lines: who it starts with, and
who may do what. It is not a configuration the kernel reads. `tre init` writes these lines as ordinary lines, by
the author `genesis`, so later they can be attacked or amended like any other.

```python
genesis(
    name = "genesis",
    seed = [
        line(["founder", "F"], why = "the founding names F"),
        line(["not", ["line", "founder", "?id"]],
             when = [["line", "founder", "?id", "?a", ["founder", "?x"]], ["neq", "?a", "genesis"]],
             why = "only the founding names a founder"),
        line(["not", ["line", "member", "?id"]],
             when = [["line", "member", "?id", "?a", ["member", "?x"]], ["unless", ["founder", "?a"]]],
             why = "only the founder appoints"),
    ],
)
```

In words: F is the founder; a line naming a founder counts only if the genesis wrote it; a line appointing a member
counts only if its author is a founder. The last two are attacks with conditions: each says "this kind of line does
not count", and the conditions say when.

**Then agents write lines.** Three of them:

    ./tre put F   '["member","ada"]'                              --trace "appointed"
    ./tre put X   '["member","X"]'                                --trace "self-appointed"
    ./tre put ada '["reviews","?m"]'     --if '["member","?m"]'   --trace "every member reviews"

**What follows** is read left to right:

![Six lines, three from the genesis and three from agents, go to the relations founder, member and reviews, which read each other; reviews(ada) rests on F's line and ada's line; X's self-appointment is defeated](docs/fig1-flow.svg)

- **Lines.** Every line has an author, a head, conditions (possibly none) and a reason. Nothing else is stored.
- **Relations are Bazel targets.** A line goes to the relation its head names, as a clause in
  `rel/<relation>/BUILD.bazel`, and the relations its conditions read become that target's deps: `member` reads
  `founder` ("only the founder appoints" asks who is a founder), `reviews` reads `member`. The writer, `tre.py`, only
  edits these files; it computes nothing.
- **Beliefs carry what they rest on.** Bazel builds `founder`, then `member`, then `reviews`. While it analyses each
  one, the rule in `tre.bzl` derives the relation's beliefs, each with the lines it rests on, and decides which
  lines count. X's appointment is defeated by "only the founder appoints". `reviews(ada)` rests on F's line and ada's
  line: if F's appointment of ada is attacked and stops counting, `member(ada)` goes, and with it `reviews(ada)`.

On disk, ada's line is this target (the clause is one escaped JSON string in the file; here it is unescaped):

    relation(
        name = "reviews",
        clauses = [{"id": "e1e57295b693", "by": "ada", "head": ["reviews", "?m"],
                    "if": [["member", "?m"]], "trace": "every member reviews",
                    "at": "2026-11-29T22:01:09.651340+00:00"}],
        deps = ["//rel/member:member", "//rel/rule:rule"],
        visibility = ["//visibility:public"],
    )

Every relation also reads `rule`, the rules in force. A new line re-derives only the relations that read it.
Measured as the targets Bazel reports configured: no change, 0; a new line in a relation nothing reads, 2 (that
relation and the status); a new line in `member`, read by two relations, 4; after the Bazel server restarts,
everything. One writer at a time: `init`, `put` and `wire` hold an exclusive lock on `rel/.lock`, so lines from
agents writing at once land one after another.

**Rules are lines too.** A line with conditions, like ada's, is a rule for its own relation. A line whose head is
`["rule", NAME, HEAD, CONDITIONS]` is a rule as data, applied in the relation HEAD names, so other lines can
derive it (an amendment adopted by a vote) and attack it (a repeal). The kernel lets anyone write such a line, so a
genesis must say who may: without that, an agent could write `member(X) if founder(?f)` and make himself a member
past "only the founder appoints". The template says only the founding may. A rule derived during a build is applied only
once its relation reads what the rule reads: Bazel rules cannot add dependencies while they run, so `./tre wire`
adds them and the next build applies the rule. A relation that decides which rules are in force stops reading
`rule`, so no relation runs under rules it helps decide.

## The kernel

1. A line is a clause with an author. It has a token $x$ and a dual $\bar{x}$ ("line $x$ does not count");
   $x \cdot \bar{x} = 0$.
2. A belief's value is a polynomial over tokens: a product within a clause, a sum across clauses.
   `unless T` is the dual of T's polynomial, so a "no" carries its reasons.
3. One least fixpoint applies the rules.
4. Quotation: a written line is the term `["line", RELATION, ID, AUTHOR, HEAD]`; a tuple of `rule` is a clause.
5. A line counts unless an attack on it, `["not", ["line", RELATION, ID]]`, counts: in, out, or undecided.

A relation is a Bazel target named by one word; it depends on the relations its lines read. Nothing is ever
overwritten: to change a line, write the new one and attack the old.

In standard terms: Datalog with stratified negation (`unless` reads only finished relations); values are provenance
polynomials with dual indeterminates, as in Grädel and Tannen, [Semiring Provenance for First-Order Model
Checking](https://arxiv.org/abs/1712.01980); attacks are settled by the grounded semantics of Dung's abstract
argumentation; and Bazel evaluates one relation per target, in dependency order, rebuilding only what a new line
can change. User-defined Bazel rules cannot have dynamic dependencies (Mokhov, Mitchell and Peyton Jones, [Build
Systems à la Carte](https://simon.peytonjones.org/assets/pdfs/build-systems-jfp.pdf)), which is why a rule derived
at run time needs `./tre wire` and a second build.

## Build your own

Copy `.claude/skills/genesis/template`, write your founding lines, and run `tre init`. The skill
`.claude/skills/genesis/SKILL.md` walks through it: the patterns for powers, independence, budgets, votes, a
harness for the world, how to test them, and the mistakes the writer will name. Agents start at `AGENTS.md`.

## Where this goes

The open question is empirical: which genesis seed produces which behaviour in agents? Run families of geneses,
compare what the agents do, and find the way from a family to the best setup, ideally one the agents choose
themselves.

Completeness has three layers, and the kernel needs a little more than it has:

1. **Expressible:** any organisation can be written down. Membership, powers, independence, budgets, votes and
   amendments can all be written as lines. Privacy cannot yet: a line's quotation holds its head, not what it reads.
2. **Reachable:** agents can actually get there from where they start. The kernel lets agents write rules and
   amend by backing; no run has yet shown agents changing their own seed.
3. **Open-ended:** it can keep growing without limit. Not shown yet.

## Licence

Apache License 2.0: see [LICENSE](LICENSE).
