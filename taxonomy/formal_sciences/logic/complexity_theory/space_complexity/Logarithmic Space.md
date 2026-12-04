# Logarithmic Space

In complexity theory, logarithmic space is the space complexity class of decision problems that can be solved by a deterministic Turing machine using an amount of work-tape space proportional to the logarithm of the input length. It is commonly denoted L or LOGSPACE. The input is placed on a read-only tape and is not counted toward the space bound; only the read/write work tapes are measured. This convention makes sublinear space meaningful, since a machine cannot even store its input in logarithmic space.

## Definition and Models

Formally, L = DSPACE(log n), where n is the length of the input and DSPACE(s(n)) is the class of languages decided by a deterministic Turing machine whose work tapes use at most O(s(n)) cells. The nondeterministic counterpart is NL = NSPACE(log n). The definition is robust under reasonable changes of model: multiple work tapes and larger alphabets do not change the class, provided the space bound is at least logarithmic. Logarithmic space is enough to store a constant number of pointers into the input, binary counters up to polynomial size, and other small auxiliary data. A function is log-space computable if it can be computed by a deterministic log-space machine with a write-only output tape.

## Examples and Complete Problems

Many natural problems lie in L. Addition, subtraction, comparison, parity, and majority of a binary string can be decided in logarithmic space. Undirected graph reachability, also called USTCON, is in L by Reingold's theorem, a result that showed the class SL of symmetric log-space problems equals L. Directed graph reachability, often called PATH or STCON, is the canonical NL-complete problem under log-space many-one reductions. Other NL-complete problems include 2-satisfiability and the emptiness problem for finite automata. Completeness is defined using log-space reductions, which are weaker than polynomial-time reductions and are appropriate for distinguishing problems within logarithmic space.

## Relations to Other Classes

The standard inclusions are L ⊆ NL ⊆ P ⊆ NP ⊆ PSPACE. The inclusion NL ⊆ P follows because a nondeterministic log-space machine has a configuration graph of polynomial size, and reachability in that graph can be decided in polynomial time. Savitch's theorem gives the stronger relation NL ⊆ DSPACE(log^2 n), since any nondeterministic computation using space s(n) can be simulated deterministically using space O(s(n)^2). The space hierarchy theorem implies that L is strictly smaller than PSPACE and that logarithmic space does not exhaust polynomial space. The Immerman–Szelepcsényi theorem states that NL = coNL, so nondeterministic logarithmic space is closed under complement. Deterministic logarithmic space is also closed under complement and under log-space reductions. It is contained in uniform NC^2, the class of problems solvable by bounded-fan-in circuits of depth O(log^2 n).

## Descriptive Complexity and Significance

In descriptive complexity, logarithmic space has logical characterizations. NL corresponds to first-order logic with transitive closure, written FO(TC), while L corresponds to first-order logic with deterministic transitive closure, written FO(DTC). These results connect space complexity to definability in finite model theory. Logarithmic space is also important because it captures computations that use only a small amount of memory, such as streaming algorithms with a logarithmic number of counters and pointer-based graph searches. Several fundamental questions remain open. It is not known whether L = NL, whether L = P, or whether NL = P. Resolving L versus NL is one of the central open problems in complexity theory, and it is closely related to the power of nondeterminism in severely memory-limited computation.
