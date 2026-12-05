# Object Level Permissions

Object level permissions are access-control rules that decide whether a specific user may perform a specific action on a specific individual resource, rather than merely on a class of resources. In the Django REST Framework (DRF), a widely used toolkit for building web APIs in Python, they are the mechanism that answers questions like "may this user edit *this* article?" instead of the coarser "may this user edit articles at all?" They matter because most real applications contain data owned by, shared with, or restricted to particular people, and a system that cannot express those distinctions either leaks data or forces awkward workarounds.

## Context and Background

DRF is built on Django, a Python web framework that pairs a request-handling layer with an object-relational mapper (ORM) that maps Python classes to database tables. DRF adds serializers (which convert model instances to and from JSON), views, and a permissions system.

DRF's permission system has two broad layers. The first is *global* or *view-level* permission: a class such as `IsAuthenticated` or `IsAdminUser` is checked once per request, before the view runs, and applies uniformly to the whole endpoint. The second is *object-level* permission: a check that runs against a particular instance, typically after the framework has fetched that instance from the database. The distinction mirrors a common security principle: authentication and coarse authorisation can be settled early, but fine-grained authorisation depends on data that is only known once the target object is loaded.

The concept is not unique to DRF. Django itself has a permission framework with model-level and per-object permissions, and many web frameworks offer comparable hooks. DRF's contribution is a clean, conventional place to put object-level logic that integrates with its generic views and viewsets.

## How Object-Level Checks Work

In DRF, object-level permission is implemented by a permission class that defines a method named `has_object_permission(self, request, view, obj)`. The framework calls this method at defined points in the request lifecycle, passing the incoming request, the view instance, and the retrieved object. The method returns `True` to allow the action and `False` to deny it; denial produces an HTTP 403 Forbidden response.

The critical subtlety is *when* the method is called. DRF invokes `has_object_permission` only in certain paths, most notably inside `get_object()`, which is used by the generic detail views and viewsets for retrieve, update, and delete operations. It is **not** called automatically for list endpoints or for object creation, because at those moments no single existing instance exists to check against. This is a frequent source of bugs and misunderstandings: developers assume an object-level rule protects an entire endpoint, when in fact it may only guard the detail routes. List endpoints must be filtered separately, commonly by overriding `get_queryset()` so that users only ever see rows they are allowed to see.

A second subtlety concerns the order of checks. DRF first evaluates the view-level `has_permission`, and only if that passes does it proceed to load an object and evaluate `has_object_permission`. Both must pass for access to be granted. The two methods therefore serve different purposes: the first can reject unauthenticated or categorically forbidden requests cheaply, while the second handles the per-instance decision.

## Common Patterns and Examples

Object-level rules usually express one of a few relationships between the user and the object.

- **Ownership.** The object has an `owner` or `author` field, and access is granted when `obj.owner == request.user`. This is the most common pattern, used for user profiles, drafts, and personal records.
- **Membership or sharing.** Access depends on whether the user appears in a related set, such as collaborators on a document or members of a project. The check inspects a many-to-many relation or a join table.
- **Role within a scope.** A user may be an administrator of one organisation but an ordinary member of another, so the rule consults the object's parent and the user's role in it.
- **Field- or state-dependent rules.** Editing may be allowed only while an object is in a draft state, or only for certain fields. Such rules often combine a permission check with validation in the serializer.

A concrete illustration: a blogging API where any authenticated user may read published posts, but only the author may edit or delete a post, and only while it is unpublished. A view-level permission of `IsAuthenticatedOrReadOnly` handles the public-read requirement, while an object-level class checks `request.user == obj.author` and the post's status on write operations. A custom list filter ensures unpublished posts by other users never appear in list responses.

DRF also ships a `DjangoObjectPermissions` class that bridges to Django's own per-object permission backend, allowing rules to be stored and administered through Django's permission machinery rather than hard-coded in Python. This is useful when permissions must be editable at runtime, though it adds setup complexity.

## Why Placement and Filtering Matter

The most consequential design point is that object-level permissions are a *guard*, not a *filter*. A guard prevents an action on an object the user has already been shown or has guessed the identifier of; a filter prevents the object from being visible in the first place. Robust APIs need both. If a list endpoint returns every row and only detail views are guarded, an attacker can still enumerate records and learn their existence, counts, and metadata — a form of information disclosure even without full access.

Because of this, the recommended practice is to make the queryset itself the primary boundary: `get_queryset()` should return only objects the requesting user is entitled to see, and object-level permission classes act as a second line of defence for the detail routes. This "defence in depth" approach means a mistake in one layer does not automatically expose data.

Performance is a related consideration. Object-level checks run per object and may trigger additional database queries — for example, following a foreign key to read the owner, or querying a membership table. On list operations this can multiply into many queries unless the queryset uses `select_related` or `prefetch_related` to load related rows efficiently. Designers therefore often prefer filtering at the database level, where the work is done in a single query, over per-object checks in Python.

## Evidence, Applications and Limitations

The pattern is well established in production APIs of many kinds: social platforms restricting posts to friends, software-as-a-service tools limiting records to a tenant, healthcare systems limiting patient data to the treating clinician, and collaborative editors limiting documents to invited users. In each case the requirement is the same — access depends on the relationship between an identified user and an identified record.

The main limitations are structural rather than controversial. DRF's object-level hook does not fire for list or create operations, so it cannot by itself implement complete authorisation; developers must remember to filter querysets and validate on creation. The hook is also synchronous and per-object, which can be inefficient at scale. And it governs only DRF's own request flow: data accessed through other channels, such as Django admin, management commands, or direct database queries, is not covered by these classes.

There is genuine debate about where authorisation logic belongs. Some developers favour permission classes that keep rules close to the API layer; others argue for centralising policy in the domain or model layer, or adopting an external policy engine, so that rules apply consistently regardless of entry point. DRF's approach is pragmatic and readable but is one convention among several, and teams with complex, auditable requirements sometimes outgrow it.

## Significance

Object-level permissions are the difference between an API that merely knows *who* is asking and one that understands *what they are asking about*. They let applications model ownership, sharing, and scoped roles directly, which is essential for privacy, multi-tenancy, and correctness. Understanding their precise trigger points — and pairing them with queryset filtering — is what separates a superficially working permission setup from a genuinely secure one.
