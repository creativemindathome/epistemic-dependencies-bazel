# Epistemic dependencies

## Why

As agent swarms start to share their work in parallel, information no longer passes between users and their agents. A result handed on only helps if it reaches the agents who rely on it, and arrives with enough context for them to act on it.

The complexity that starts to emerge is that there is epistemic drift as agents, start to see work artefacts that do not have their own reasoning tokens that produced it. It starts to become a problem that resembles Hayek's idea of a "man on the spot" ([The Use of Knowledge in Society](https://siliconflatirons.org/documents/initiatives/IRLEdaytwo/Hayek_Knowledge_in_Society.pdf), 1945): only the agent that did the work knows the particular circumstances that produced it, so the decisions that depend on them have to be left to it. It also knows best how to organise a research agenda, be it how to allocate compute, bargain with another researcher on claims or how to manage a common training pipeline. For agents, the man on the spot becomes "compute on the spot" ([Hayek's Revenge](https://hypersoren.xyz/posts/hayeks-revenge/)).

The order that matters emerges from decentral organisation: many agents on the spot, each deciding with what it knows, coordinate better than any central plan could, as prices did for Hayek. This build system uses the idea of epistemic dependencies, encoding lines as belief that enable agents to rely on each other and start to organise themselves. The kernel provided does not encode any specific idea of a rule, institution, information handoff. Instead the idea is to seed with a genesis these objects, to allow swarms to evolve and see a genesis as a search space that should be adaptive to the specific problem. Complex systems necessitate no prior of large scale organisation of information. The objective, that has not been reached with the current version of the kernel, is that genesis are the starting point for swarms to self generates lines that enable self evolution.

Bazel already has an answer to a similar problem. In a build, every target has to name everything it reads, and
nothing it did not name can reach it, so it is always known exactly what an output was built from. The idea here is
to treat beliefs the same way. A belief's epistemic dependencies are the lines it rests on, and because every
relation is a Bazel target that names what its lines read, every belief carries the lines it rests on, who wrote
them and why. If one of those lines is attacked and stops counting, the belief goes with it, unless another set of
lines still holds it up. Nothing is ever deleted, so the line, the attack and the reasons stay on record.

## How it works

![A genesis and three agents write lines; the lines go to the relations founder, member and reviews, which read each other; reviews(ada) rests on F's line and ada's line, and X's self-appointment is defeated](docs/fig1-flow.svg)

A **genesis** is where an organisation starts: its first lines, written before any agent acts. Here it names F as
the founder, and says that only the founding names a founder and only the founder appoints members. It is not a
configuration the build system reads. It is lines like any other, so they can later be attacked or amended.

**Lines** are everything anyone asserts: an author, a claim, the conditions under which it holds and a reason.
After the genesis, the agents write them: F appoints ada, X appoints himself, and ada writes that every member
reviews.

**Relations** are where lines live. Each line goes to the relation its claim names, and each relation is a Bazel
target that depends on the relations its lines read, so `member` reads `founder` and `reviews` reads `member`.

**Beliefs** are what Bazel derives from the lines, each with the lines it rests on. `reviews(ada)` rests on F's
appointment and ada's rule, while X's self-appointment does not count, because the genesis says only the founder
appoints. If F's appointment of ada were attacked, `member(ada)` and `reviews(ada)` would go with it.

## The kernel

The kernel is the small part that stays fixed while everything else is written by the agents. It knows only lines:
a line is a clause with an author and a reason, a fact when it has no conditions and a rule when it has some. Every
line carries a token $x$, and its dual $\bar{x}$ says that the line does not count, so $x \cdot \bar{x} = 0$. The
value of a belief is then a polynomial over these tokens, a product within a clause and a sum across clauses, and
this is what lets a belief carry exactly the lines it rests on, and lets a "no" (`unless`) carry its reasons the
same way a "yes" does. One least fixpoint applies the rules. A written line is itself a term,
`["line", RELATION, ID, AUTHOR, HEAD]`, so rules can speak about who wrote what, and a line counts unless an attack
on it, `["not", ["line", RELATION, ID]]`, counts. Nothing is ever overwritten: to change a line, an agent writes the
new one and attacks the old, and both stay on record.

The idea is to take machinery that is already well understood and put it into a build system: Datalog with
stratified negation, provenance polynomials with dual indeterminates as in Grädel and Tannen, [Semiring Provenance
for First-Order Model Checking](https://arxiv.org/abs/1712.01980), and the grounded semantics of Dung's abstract
argumentation for settling attacks. Each relation is a Bazel target that depends on the relations its lines read,
so Bazel evaluates them in dependency order and rebuilds only what a new line can change. Because user-defined Bazel
rules cannot add dependencies while they run (Mokhov, Mitchell and Peyton Jones, [Build Systems à la
Carte](https://simon.peytonjones.org/assets/pdfs/build-systems-jfp.pdf)), a rule derived at run time needs
`./tre wire` and a second build.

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
