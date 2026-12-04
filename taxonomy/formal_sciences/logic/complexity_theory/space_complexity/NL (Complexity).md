# NL (Complexity)

In computational complexity theory, **NL** is the class of decision problems that can be solved by a nondeterministic Turing machine using an amount of working memory that grows only logarithmically in the size of the input. It is one of the central classes in the study of space complexity, the branch of complexity theory concerned with how much memory a computation requires rather than how much time it takes.

## Definition

A language L belongs to NL if there exists a nondeterministic Turing machine M such that:

- M decides L: it accepts exactly the strings in L and rejects all others.
- M uses O(log n) space on its work tapes, where n is the length of the input.

The input itself is typically read-only and is not counted against the space bound, since otherwise the machine could not even read its whole input within logarithmic space. This convention distinguishes space complexity from time complexity and is standard throughout the field.

## The Reachability Problem

The canonical complete problem for NL is **st-connectivity** (also called graph reachability): given a directed graph and two distinguished vertices s and t, determine whether there is a directed path from s to t. This problem is NL-complete under log-space reductions, meaning it lies in NL and every other problem in NL reduces to it using only logarithmic working space.

The membership of st-connectivity in NL is easy to see: a nondeterministic machine can guess a path step by step, storing only the identity of the current vertex, which requires logarithmic space. The completeness direction is proved by simulating an arbitrary log-space nondeterministic machine's configuration graph and reducing acceptance to a reachability question.

## Relation to Other Classes

NL sits between two well-known classes:

- **L** (deterministic log-space) is contained in NL, since a deterministic machine is a special case of a nondeterministic one.
- **NL** is contained in **P**, because a log-space machine has only polynomially many configurations, so its computation can be simulated deterministically in polynomial time.

Whether L = NL is a major open problem, closely related to the P versus NP question. It is widely conjectured that L is strictly smaller than NL, but no proof is known.

## NL and co-NL

The complement of a class C, written co-C, consists of the complements of all languages in C. For nondeterministic classes, closure under complement is not automatic. The **Immerman–Szelepcsényi theorem**, proved independently in 1987, established that NL = co-NL. This was a surprising result, since the analogous question for NP (whether NP = co-NP) remains open and is generally believed to have a negative answer. The theorem implies that nondeterministic log-space computation is closed under complementation, a property that fails for many other nondeterministic models.

## NL-Complete Problems

Beyond st-connectivity, several natural problems are NL-complete:

- **2-SAT**: deciding satisfiability of Boolean formulas in conjunctive normal form with at most two literals per clause.
- **Reachability in undirected graphs** is complete for the subclass **SL** (symmetric log-space), which was shown to equal L by Reingold in 2004, and therefore lies in L rather than being NL-complete unless L = NL.
- **Context-free grammar emptiness** and related formal-language problems.

## Descriptive Complexity

In descriptive complexity, NL corresponds to the set of properties expressible in **first-order logic with transitive closure** (FO(TC)), or equivalently, in existential second-order logic with a transitive closure operator. This characterization links space complexity to logic and database theory, where reachability queries are fundamental.

## Significance

NL occupies a pivotal position in space complexity. It is the smallest widely studied class that captures nondeterministic reachability, and its complete problems arise naturally in graph theory, logic, and formal languages. The unresolved questions surrounding it—chiefly L versus NL—remain among the most important open problems in theoretical computer science.
