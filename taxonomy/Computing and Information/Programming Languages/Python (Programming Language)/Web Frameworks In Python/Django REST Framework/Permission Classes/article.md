# Permission Classes

A permission class in Django REST Framework (DRF) is a small, reusable Python object that decides whether an incoming HTTP request should be allowed to proceed to a view. Along with authentication classes, which establish *who* is making a request, permission classes answer the separate question of *whether* that identity is allowed to perform the requested action, and they are the primary mechanism by which DRF applications enforce access control.

## What permission classes are and why they matter

DRF is a toolkit for building Web APIs on top of Django, a Python web framework. In a typical DRF view, a request passes through several stages: authentication, permission checking, throttling, and finally the view logic that produces a response. Permission classes occupy the stage immediately after authentication. Once the framework knows the identity of the caller—or knows that the caller is anonymous—each configured permission class is consulted in turn. If any of them refuses, the request is rejected before any business logic runs.

This placement is significant. Because permissions are evaluated before the view body executes, they act as a uniform gate: developers do not have to remember to check authorization inside every handler. The check is declarative, expressed as a list of classes attached to a view, and the framework enforces it consistently. This makes permission classes the natural home for rules such as "only authenticated users may read this," "only the owner may edit this object," or "only staff may create records."

The concept is closely related to two neighbours. Authentication classes establish identity; permissions consume that identity. Throttling classes limit request rates; permissions decide access. Together these form DRF's request pipeline, and permission classes are the component most directly concerned with security policy.

## Where permission classes sit in DRF's design

DRF grew out of Django's class-based views, which already had a notion of mixing reusable behaviour into views. DRF generalised this into a pluggable system of policies, of which permissions are one. The design reflects a general principle in the framework: cross-cutting concerns such as authentication, permissions, throttling, and content negotiation are handled by small, swappable components rather than being hard-coded into each view.

Two base view types exist in DRF. Function-based views use the `@api_view` decorator, while class-based views derive from `APIView` or from the higher-level generic and viewset classes. All of them expose a `permission_classes` attribute (or parameter) that accepts a list of permission classes. The framework instantiates each class per request and calls its methods, so a permission class is typically a stateless class with one or two methods rather than an object holding configuration.

Because permissions are ordinary Python classes, they compose naturally. A view can combine several, and the framework applies them with a simple rule: every permission in the list must grant access for the request to proceed. This "all must pass" behaviour is a deliberate and important design choice, discussed further below.

## How a permission class works

A permission class implements one or both of two methods:

- `has_permission(self, request, view)` — called for every request. It receives the request object (which carries `request.user` and `request.auth` after authentication) and the view instance. Returning `True` allows the request to continue; returning `False` denies it.
- `has_object_permission(self, request, view, obj)` — called only when a view operates on a specific object, such as retrieving or updating a single record. It additionally receives the object being accessed, enabling per-object rules like ownership checks.

The distinction matters. `has_permission` is a coarse, view-level check that cannot see which particular record is involved. `has_object_permission` is a fine-grained check that runs after the object has been fetched. DRF calls the object-level method through a helper, typically `self.check_object_permissions(request, obj)`, which generic views invoke automatically before returning an object. A custom view that fetches objects manually must call this helper itself, or object-level permissions will silently not run—a common source of bugs.

When a check fails, DRF raises an exception that the framework converts into an HTTP response. If the caller is unauthenticated, the response is typically 401 Unauthorized, prompting the client to supply credentials; if the caller is authenticated but not allowed, the response is 403 Forbidden. This distinction is useful to API clients because it tells them whether retrying with credentials could help.

A minimal custom permission illustrates the pattern:

```python
from rest_framework.permissions import BasePermission

class IsOwnerOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return obj.owner == request.user
```

Here safe, read-only methods are always allowed, while modifying methods require the requester to own the object. `BasePermission` is the base class that supplies default `True` implementations of both methods, so subclasses override only what they need.

## Built-in permissions and common patterns

DRF ships with several ready-made permission classes that cover the most frequent needs:

- `AllowAny` — permits everyone, authenticated or not. It is the default when no authentication is configured, which is why an API can appear open until permissions are explicitly set.
- `IsAuthenticated` — permits only users who have successfully authenticated. This is the most common baseline for private APIs.
- `IsAdminUser` — permits only users whose `is_staff` flag is true, a Django convention for administrative access.
- `IsAuthenticatedOrReadOnly` — permits anyone to read, but requires authentication to write. This suits public content APIs where browsing is open but editing is restricted.
- `DjangoModelPermissions` and `DjangoObjectPermissions` — bridge DRF to Django's built-in model-level permission system, mapping HTTP methods (view, add, change, delete) to Django's corresponding permissions.

Beyond these, developers write custom classes for domain rules: ownership, membership in a group, subscription tier, object state (for example, a published article being editable only by its author), or time-based access. Many projects also define a project-wide default by setting `DEFAULT_PERMISSION_CLASSES` in DRF's settings, so that every view inherits a sensible baseline and individual views opt out or tighten the rule.

A frequent idiom is to combine a global default such as `IsAuthenticated` with a per-view addition like `IsOwnerOrReadOnly`, giving both a broad gate and a specific object rule.

## Evidence, applications and practical use

Permission classes are used wherever a Django-based API must control access—internal services, mobile backends, public APIs with user accounts, and administrative interfaces. Their value is most visible in what they prevent: unauthorized reads of private data, unauthorized writes, and privilege escalation. Because the check runs before view logic, a misconfigured permission fails closed in the sense that it denies access rather than exposing data, provided a restrictive default is set.

Their declarative nature also aids auditing. A reviewer can read a view's `permission_classes` list and understand its access policy without tracing through handler code. This is a genuine advantage over scattering `if` statements throughout views, though it depends on developers actually setting the list rather than relying on permissive defaults.

The framework's own documentation and community practice provide the main evidence of how the feature behaves; the semantics are defined by DRF's source and are stable across recent versions. Interpretation enters when teams decide *what* policies to encode—whether ownership should be strict, whether staff should bypass object rules, and similar judgment calls that the framework deliberately leaves open.

## Debates, limitations and common misunderstandings

Several points are worth flagging. First, the "all permissions must pass" rule surprises some developers who expect a list to behave like a logical OR. It does not: adding a permission makes a view *more* restrictive, not less. To express "either A or B," a developer must write a single class that returns `True` if either condition holds, rather than listing two classes.

Second, object-level permissions are easy to overlook. `has_object_permission` runs only when a view fetches a single object through the standard helpers. List endpoints, custom queries, and manually retrieved objects can bypass it, so a view that looks protected may leak data through a collection route. This is a recurring, well-known pitfall rather than a framework defect.

Third, the default permissiveness is a security consideration. If authentication is not configured, `AllowAny` applies, and APIs can be unintentionally public. Best practice is to set a restrictive global default and relax it deliberately.

Fourth, permissions are not a substitute for authentication quality, input validation, or object-level filtering in querysets. They are one layer in a defence-in-depth approach. Some practitioners argue that authorization logic belongs in a dedicated policy layer or a third-party library; DRF's built-in system is intentionally minimal, and larger projects sometimes adopt more expressive external packages. There is no universal consensus on where the line between "framework permission" and "application policy" should fall, and the choice often reflects team size and the complexity of the access rules rather than a technical necessity.
