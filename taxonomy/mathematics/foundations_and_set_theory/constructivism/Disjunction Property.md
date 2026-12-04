# Disjunction Property

The **disjunction property** is a property of certain formal systems in mathematical logic, most prominently those associated with constructivism. A formal system \( S \) has the disjunction property if, whenever a disjunction \( A \lor B \) is provable in \( S \), then either \( A \) is provable in \( S \) or \( B \) is provable in \( S \). In symbols:

\[
\vdash_S A \lor B \quad \Longrightarrow \quad \vdash_S A \ \text{or} \ \vdash_S B.
\]

This property is closely related to the notion of a *constructive* or *intuitionistic* proof: a proof of a disjunction should provide a proof of one of the disjuncts.

## Background and Motivation

In classical logic, the disjunction property fails. For example, the law of excluded middle gives a proof of \( P \lor \neg P \) for any proposition \( P \), but neither \( P \) nor \( \neg P \) need be provable. More generally, classical logic allows non-constructive proofs of disjunctions via indirect arguments. Constructive systems, such as intuitionistic logic and its extensions, are designed to avoid such non-constructive reasoning, and many of them satisfy the disjunction property.

The disjunction property is one of several related properties that characterize constructive systems. Others include the **existence property** (if \( \exists x \, A(x) \) is provable, then \( A(t) \) is provable for some term \( t \)) and the **numerical existence property**. Together they express the idea that a proof of an existential or disjunctive statement should yield explicit witnesses.

## Intuitionistic Propositional and Predicate Logic

Intuitionistic propositional logic (IPC) has the disjunction property. This can be proved by various methods, including Kripke semantics, the Curry–Howard correspondence, or proof-theoretic arguments such as cut elimination in sequent calculus. In natural deduction, the property follows from the fact that a normal form proof of \( A \lor B \) must end with an introduction rule for disjunction, thereby exhibiting a proof of \( A \) or of \( B \).

Intuitionistic predicate logic (IQC) also has the disjunction property, but the proof is more delicate because of the interaction with quantifiers. The property holds for closed formulas: if \( \vdash A \lor B \) with no free variables, then \( \vdash A \) or \( \vdash B \). For open formulas, the property may fail unless one restricts to sentences or adds conditions.

## Extensions and Variants

Many extensions of intuitionistic logic preserve the disjunction property. For instance, intuitionistic logic with additional axioms that are *disjunction-free* (such as the axiom of choice or certain Church's thesis formulations) often retains the property. However, adding the law of excluded middle destroys it immediately.

Intermediate logics—propositional logics between intuitionistic and classical logic—may or may not have the disjunction property. A well-known example is the logic of the weak law of excluded middle, which lacks the disjunction property. The disjunction property is therefore a useful criterion for distinguishing constructive from non-constructive intermediate logics.

In modal logic, the disjunction property has an analogue for the modal operator: a modal system has the disjunction property if \( \vdash \Box A \lor \Box B \) implies \( \vdash \Box A \) or \( \vdash \Box B \). This is related to the **modal disjunction property** and is studied in provability logic and elsewhere.

## Proof-Theoretic Significance

The disjunction property is often proved using normalization or cut-elimination theorems. In natural deduction, a proof in normal form of a disjunction must end with a disjunction introduction, so the last step determines which disjunct is proved. In sequent calculus, cut elimination ensures that a proof of \( \vdash A \lor B \) can be transformed into a cut-free proof, whose final inference is a right disjunction rule. This yields a direct proof of the property.

The property also has computational content via the Curry–Howard correspondence: a proof of \( A \lor B \) corresponds to a program of sum type, and the disjunction property says that any closed program of sum type reduces to an injection into one of the summands.

## Related Concepts

- Existence property
- Intuitionistic logic
- Constructive mathematics
- Curry–Howard correspondence
- Cut elimination
- Intermediate logic
- Kripke semantics
