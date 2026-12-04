# Cubical Type Theory

Cubical type theory is a variant of dependent type theory in which the identity type is not taken as primitive but is instead derived from a richer structure of paths, called the interval. It provides a computational interpretation of homotopy type theory, in which types are treated as spaces, terms as points, and identity proofs as paths. The central achievement of cubical type theory is that it makes the univalence axiom and higher inductive types compute, meaning that proofs and programs written in the theory can be evaluated by a machine.

## Background and Motivation

In Martin-Löf type theory, the identity type expresses when two terms are equal. Under the homotopy interpretation, a proof of identity is a path between two points. Ordinary type theory treats this identity type as an inductive family with a single constructor for reflexivity, which makes it difficult to describe higher-dimensional structure. Homotopy type theory adds the univalence axiom, stating that equivalent types are identical, but this axiom is not computational in the standard formulation: it blocks the evaluation of terms that depend on it.

Cubical type theory arose to repair this defect. By building paths directly into the syntax, it gives a constructive account of identity in which univalence holds and reduces.

## The Interval and Paths

The distinguishing feature of cubical type theory is a formal interval, usually written I, with two endpoints 0 and 1. A path between two points a and b in a type A is a function from the interval into A that returns a at 0 and b at 1. This is the origin of the name "cubical": an n-dimensional cube is a map from the n-fold product of the interval into a type. A square, for example, is a map from I × I into A, and it can represent a homotopy between two paths.

Because paths are ordinary functions, they can be applied, composed, and reversed by manipulating the interval. Path composition is not a primitive operation but is defined using the interval, and it computes on concrete paths.

## Kan Operations and Fibrations

For the interval-based definition of path to behave like identity, types must satisfy a fibrancy condition. In cubical type theory, types are equipped with Kan operations, which fill open boxes: given a partially defined cube with a missing face, the Kan operation produces the missing face. These operations generalize the lifting property of Kan fibrations in algebraic topology. Different formulations of cubical type theory choose different Kan structures, such as uniform Kan operations or the older notion of composition and transport. The fibrancy condition ensures that paths can be composed and that transport along a path is well behaved.

## Univalence and Higher Inductive Types

The univalence axiom is provable in cubical type theory. The proof constructs a path between types from an equivalence, using the interval to interpolate between the domain and codomain. Because this construction is defined by computation rules on the interval, univalence becomes a theorem with computational content rather than an uninterpreted axiom.

Higher inductive types, which allow constructors for paths and higher paths, are also supported. Examples include the circle, the torus, and quotients. In cubical type theory, these types are given point constructors and path constructors, and their eliminators compute on both.

## Variants and Implementations

Several systems realize cubical type theory. Cubical Agda extends the Agda proof assistant with an interval and Kan operations. Other implementations include redtt and cooltt, based on a two-level or Cartesian formulation. The Cartesian cubical model, developed by Angiuli, Brunerie, Coquand, Harper, Licata, and others, uses a different collection of Kan operations and has been shown to satisfy the canonicity property. The De Morgan and BCH cubical sets models provide the semantic foundation, interpreting types as presheaves on a category of cubes with suitable structure.

## Significance

Cubical type theory supplies a computational foundation for homotopy type theory. It shows that univalence and higher inductive types are consistent with a constructive, proof-relevant notion of identity, and it connects type theory to algebraic topology and category theory. Its proof assistants allow mathematicians and computer scientists to formalize results in homotopy theory and to extract programs from proofs, making the abstract homotopy interpretation concrete and executable.
