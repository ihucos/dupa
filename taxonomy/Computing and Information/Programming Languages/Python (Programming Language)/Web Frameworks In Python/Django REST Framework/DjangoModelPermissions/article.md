# DjangoModelPermissions

`DjangoModelPermissions` is a permission class provided by Django REST Framework (DRF), the widely used toolkit for building Web APIs on top of the Django web framework in Python. It is a reusable authorization component that decides whether an incoming HTTP request should be allowed to proceed, based on the Django permissions the authenticated user holds for the model that the view operates on. Its significance lies in the fact that it connects DRF's request handling to Django's long-established, database-backed permission system, letting developers reuse one authorization model across both the traditional Django admin and a modern REST API.

## Definition and context

To understand `DjangoModelPermissions`, it helps to separate three layers. Django itself ships with an authentication and authorization system: users, groups, and a set of permissions attached to each model. By default, Django creates four permissions per model — typically named `add`, `change`, `delete`, and `view` — and stores them in the database. A user gains a permission either directly or through membership in a group. Django's admin interface and its `PermissionRequiredMixin` use these permissions to gate access.

Django REST Framework builds on top of Django to provide serializers, views, routers, and a pluggable authentication and permission layer. DRF's permission classes are small objects with a method such as `has_permission(request, view)` that return `True` or `False`. DRF ships several built-in permission classes, including `AllowAny`, `IsAuthenticated`, `IsAdminUser`, and `DjangoModelPermissions`. The last of these is the bridge: it reads the Django model permissions for the user and maps them onto HTTP methods.

The class exists because API authorization has a natural correspondence with CRUD (create, read, update, delete) operations, and Django's per-model permissions already express those operations. Rather than invent a parallel scheme, `DjangoModelPermissions` reuses the existing one.

## How it works

`DjangoModelPermissions` is applied by listing it in the `permission_classes` attribute of a DRF view or viewset, or by setting it as a default in DRF's settings. When a request arrives, DRF runs authentication first, so `request.user` is populated. The permission class then inspects the view to determine which model it concerns, and checks whether the user has the relevant permission for that model.

The mapping between HTTP methods and Django permissions is the core mechanism:

- `GET`, `HEAD`, and `OPTIONS` requests require the `view` permission (in older versions of DRF, before the `view` permission was added to Django, read access was handled differently).
- `POST` requests require the `add` permission.
- `PUT` and `PATCH` requests require the `change` permission.
- `DELETE` requests require the `delete` permission.

If the user lacks the required permission, DRF returns an HTTP 403 Forbidden response (or 401 Unauthorized if the user is not authenticated and no authenticator succeeded).

A crucial detail is that `DjangoModelPermissions` does not itself authenticate anyone. It assumes authentication has already happened. If the request is unauthenticated, `request.user` is an anonymous user, which has no model permissions, so access is denied. This is why `DjangoModelPermissions` is almost always paired with an authentication class such as `SessionAuthentication` or `TokenAuthentication`, and often with `IsAuthenticated` listed alongside it for clarity.

The class works with both function-based and class-based views, though it is most naturally used with DRF's `ViewSet` and generic view classes, which expose a `queryset` or `get_queryset()` method. DRF uses that queryset to infer the model. If a view does not define a queryset or a `get_queryset()` method, `DjangoModelPermissions` cannot determine the model and will raise an error, so the view must supply one.

## Variants and related classes

DRF provides a small family of related permission classes that refine the basic idea.

`DjangoModelPermissionsOrAnonReadOnly` behaves like `DjangoModelPermissions` but grants read-only access to anonymous users. This is useful for public APIs where anyone may browse but only authenticated users with the right permissions may modify data.

`DjangoObjectPermissions` extends the concept to the level of individual objects rather than whole models. Instead of asking "may this user add any item of this model?", it asks "may this user change *this particular* item?" It relies on a permission backend (such as `django-guardian` or a custom backend) that supports per-object permissions, and it typically uses `has_object_permission()` in addition to `has_permission()`. This distinction matters because model-level permissions are coarse: a user with `change` permission on a model can change every instance, which is often too broad.

Developers can also subclass `DjangoModelPermissions` to customize the method-to-permission mapping, for example to require a custom permission for a particular action, or to treat `POST` on a "list" endpoint differently from `POST` on a detail endpoint.

## Evidence and applications

The behavior of `DjangoModelPermissions` is documented in DRF's official documentation and is observable directly in practice: enabling it on a viewset and then testing requests with users who hold or lack the corresponding permissions produces predictable 200 or 403 responses. This makes it a well-understood, testable component rather than a matter of interpretation.

Typical applications include administrative or internal APIs where the same permission structure used in the Django admin should govern API access, and content-management systems where editors, reviewers, and administrators are distinguished by group membership and model permissions. Because permissions live in the database and can be managed through the admin, non-developers can often adjust access without code changes.

A common pattern is to combine `DjangoModelPermissions` with DRF's `IsAuthenticated` and with a custom `has_object_permission` check for finer control, since model-level permissions alone rarely express ownership rules such as "users may edit only their own records."

## Limitations and debates

The main limitation is granularity. Model permissions are all-or-nothing per operation per model. A user either can change any instance or none. Real applications frequently need row-level rules (own records only, records in a department, records in a certain state), and `DjangoModelPermissions` cannot express these on its own. This is the most common reason developers move to `DjangoObjectPermissions` or write custom permission classes.

Another limitation is coupling to the model. Because the class infers the model from the view's queryset, views that operate on non-model data, aggregate multiple models, or use custom actions may need explicit handling. DRF's `@action` decorator for extra viewset routes, for instance, does not automatically map to a model permission in the way standard CRUD methods do, so developers often override `get_permissions()` or the permission mapping.

There is also a design debate about whether reusing Django's model permissions for APIs is the right abstraction. Proponents value consistency: one permission system, one source of truth, less duplication. Critics argue that API authorization often follows different rules from admin authorization — an API might expose a narrower or differently shaped set of operations — and that forcing the two together can produce awkward mappings. DRF's own inclusion of both model-level and object-level classes reflects this tension rather than resolving it.

Finally, there is a security consideration: because `DjangoModelPermissions` denies unauthenticated requests by default, it is safe in that respect, but it is not a substitute for authentication configuration. Misconfiguring authentication, or forgetting to include the permission class on a view, leaves endpoints open. DRF's defaults are permissive (`AllowAny`), so authorization must be added deliberately.

## Why it matters

`DjangoModelPermissions` matters because it is the standard, idiomatic way to tie DRF APIs to Django's permission system, and it illustrates a broader principle in framework design: reuse existing, well-tested infrastructure rather than build parallel mechanisms. For many projects it provides adequate authorization with minimal code, and it serves as the conceptual foundation on which more granular schemes — object-level permissions, custom backends, and third-party libraries — are built. Understanding it clarifies the distinction between authentication (who you are) and authorization (what you may do), and between model-level and object-level control, which are central concerns in any web API.
