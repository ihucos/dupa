# Fibered Category

In category theory, a fibered category is a functor between categories that behaves like a family of categories indexed by the objects of another category, with a well-behaved notion of pulling back objects and morphisms along morphisms in the base. Fibered categories provide a general framework for studying indexed families of structures and are central to descent theory, stacks, and the semantics of dependent type theory.

## Motivation

Given a functor \( p : \mathcal{E} \to \mathcal{B} \), one may think of \( \mathcal{B} \) as a base category and of the fiber \( \mathcal{E}_I \) over an object \( I \) of \( \mathcal{B} \) as the category of objects lying over \( I \). The functor \( p \) alone does not guarantee that these fibers interact coherently. A fibered structure requires that every morphism \( f : J \to I \) in the base induces a functor between fibers in the reverse direction, called a pullback or reindexing functor, and that these functors compose strictly.

## Cartesian Morphisms

The key notion is that of a Cartesian morphism. Let \( p : \mathcal{E} \to \mathcal{B} \) be a functor, and let \( g : X \to Y \) be a morphism in \( \mathcal{E} \) with \( p(g) = f : J \to I \). The morphism \( g \) is Cartesian over \( f \) if for every object \( Z \) in \( \mathcal{E} \) and every pair of morphisms \( h : Z \to Y \) and \( v : p(Z) \to J \) in \( \mathcal{B} \) with \( p(h) = f \circ v \), there exists a unique morphism \( u : Z \to X \) such that \( p(u) = v \) and \( g \circ u = h \). Intuitively, \( g \) is a universal lift of \( f \) that serves as a pullback of \( Y \) along \( f \).

A functor \( p : \mathcal{E} \to \mathcal{B} \) is a fibered category, or a fibration, when for every morphism \( f : J \to I \) in \( \mathcal{B} \) and every object \( Y \) in the fiber over \( I \), there exists a Cartesian morphism over \( f \) with codomain \( Y \). The domain of such a morphism is then a pullback of \( Y \) along \( f \), typically written \( f^{*}Y \).

## The Fibered Category Structure

When \( p \) is a fibration, the choice of Cartesian lifts for each \( f \) and \( Y \) yields reindexing functors \( f^{*} : \mathcal{E}_I \to \mathcal{E}_J \) between fibers. These functors are functorial up to canonical isomorphism: there are natural isomorphisms \( (g \circ f)^{*} \cong f^{*} \circ g^{*} \) and \( \mathrm{id}^{*} \cong \mathrm{id} \), subject to coherence conditions. A cleavage is a specific choice of Cartesian lifts; a split fibration is one for which the reindexing functors compose strictly on the nose.

The dual notion is that of an opfibration, in which Cartesian morphisms are replaced by cocartesian morphisms, giving pushforward functors along base morphisms. A functor that is both a fibration and an opfibration is called a bifibration.

## Examples

The canonical example is the codomain fibration: for any category \( \mathcal{B} \), the functor \( \mathrm{cod} : \mathcal{B}^{\to} \to \mathcal{B} \) from the arrow category of \( \mathcal{B} \) to \( \mathcal{B} \) sending each morphism to its codomain is a fibration. The fiber over an object \( I \) is the slice category \( \mathcal{B}/I \), and pullback along \( f : J \to I \) is given by base change.

Another fundamental example is the family fibration: for a category \( \mathcal{C} \), the functor from the category of set-indexed families of objects of \( \mathcal{C} \) to the category of sets is a fibration whose fiber over a set \( I \) is the functor category \( \mathcal{C}^I \). This construction underlies the interpretation of dependent types as families of types.

Further examples include the fibration of modules over rings, where base change is extension or restriction of scalars, and the fibration of categories over a base used in the theory of stacks.

## Relation to Indexed Categories

Fibered categories are equivalent, in a suitable sense, to indexed categories, which are pseudofunctors \( \mathcal{B}^{\mathrm{op}} \to \mathbf{Cat} \). The Grothendieck construction converts an indexed category into a fibered category, and conversely every fibration gives rise to an indexed category via its reindexing functors. This correspondence makes fibered categories a convenient strict model for the often only pseudo-functorial data of an indexed family of categories.

## Significance

Fibered categories generalize the notion of a presheaf of categories and are a foundational tool in algebraic geometry, where they appear in the definition of stacks and in descent theory. In logic and computer science, they model type dependency and provide semantics for dependent type theories. Their strict functorial presentation makes them well suited to internalization in other categories, including topoi and model categories.
