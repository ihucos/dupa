# Extensional Type Theory

Extensional type theory is a variety of type theory in which types are identified by the principle of **propositional extensionality**: two types are equal whenever they have the same elements. This contrasts with intensional type theory, where type equality is a stricter, syntactic notion determined by how a type is defined rather than by its extension.

## Core Principle

In extensional type theory, the central rule is **type extensionality**. If \(A\) and \(B\) are types and there is a bijection (or, in the propositional case, a logical equivalence) between them, then \(A = B\). More formally, the theory typically includes an axiom or rule stating that propositional equality of types coincides with definitional equality.

This means that the identity type \(a =_A b\) behaves as a genuine proposition: any two proofs of the same identity are themselves equal. This property is known as **proof irrelevance** for identity proofs, or **uniqueness of identity proofs** (UIP). In extensional type theory, all identity proofs are definitionally equal, so the type \(a =_A b\) is either empty or a singleton.

## Relationship to Intensional Type Theory

Intensional type theory distinguishes between **definitional equality** (also called judgmental equality), which is decidable and syntactic, and **propositional equality**, which is the internal identity type. In intensional systems, two types can be propositionally equal without being definitionally equal, and identity proofs may carry nontrivial structure—a fact exploited by homotopy type theory.

Extensional type theory collapses this distinction. It adds the **reflection rule** or **equality reflection**: from a proof of \(a =_A b\), one may infer the definitional equality \(a \equiv b\). Consequently, type checking in extensional type theory is undecidable in general, because it requires deciding whether two arbitrary terms are definitionally equal.

## Historical Development

Extensional type theory originates in the work of **Per Martin-Löf**, who formulated both intensional and extensional versions of his constructive type theory in the 1970s. The extensional version was intended to capture a more mathematical notion of equality, closer to the practice of informal mathematics, where one freely replaces equal objects. However, the undecidability of type checking made the extensional variant less suitable for implementation in proof assistants.

## Formal Features

Key rules characterizing extensional type theory include:

- **Equality reflection**: \(p : a =_A b\) implies \(a \equiv b\).
- **Function extensionality**: if \(f\) and \(g\) are pointwise equal on their domain, then \(f = g\). This is derivable in extensional type theory but must be added as an axiom in intensional systems.
- **Proposition extensionality**: logically equivalent propositions are equal.
- **Uniqueness of identity proofs**: any two proofs of an identity are equal.

These features make the theory conceptually elegant but computationally problematic.

## Computational Interpretation

Because definitional equality is undecidable, extensional type theory does not have a direct computational interpretation as a programming language with decidable type checking. Nevertheless, it can be given meaning through **set-theoretic models**, where types are interpreted as sets and equality is literal set equality. It also admits **realizability** and **categorical** semantics, though these are more subtle than for intensional systems.

## Influence and Legacy

Extensional type theory influenced the design of early proof assistants and the development of **Nuprl**-style systems, which use extensional equality and computational equivalence. Its limitations motivated the rise of intensional type theory, which underlies **Coq**, **Agda**, and **Lean**. Nonetheless, ideas from extensional type theory persist in the form of **extensionality axioms** added to intensional systems, and in the study of **observational equality** and **cubical type theory**, which seek to recover extensional reasoning while retaining decidability.
