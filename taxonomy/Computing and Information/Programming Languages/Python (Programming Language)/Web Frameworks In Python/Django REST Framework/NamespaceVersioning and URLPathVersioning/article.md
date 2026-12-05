# NamespaceVersioning and URLPathVersioning

NamespaceVersioning and URLPathVersioning are two built-in API versioning schemes in the Django REST Framework (DRF), a widely used toolkit for building Web APIs in Python. Both determine which version of an API a client is requesting by inspecting the URL, but they differ in where the version identifier appears: NamespaceVersioning encodes it in a URL namespace, while URLPathVersioning places it directly in the path. They matter because API versioning is the mechanism that lets a service evolve—adding fields, changing behaviour, retiring endpoints—without breaking existing clients, and these two classes represent the two most common URL-based approaches to that problem.

## Context: versioning in DRF

DRF is built on Django, a Python web framework, and provides abstractions for serialising data, routing requests and negotiating content. An API versioning scheme answers a single question: given an incoming request, which version of the API should handle it? DRF exposes this through a pluggable `versioning_class`, and the framework ships several implementations, including `QueryParameterVersioning` (version in a query string such as `?version=1`), `AcceptHeaderVersioning` (version in a custom HTTP header), `HostNameVersioning` (version in the subdomain) and the two discussed here.

When a versioning class is configured, DRF attaches the detected version to `request.version` and the scheme name to `request.versioning_scheme`. Application code, most commonly the `get_serializer_class` or `get_queryset` methods of a view, can then branch on `request.version` to return different behaviour. If no version can be determined, DRF raises an error unless a `default_version` is configured. This design keeps version detection separate from version handling, so the same view logic can serve multiple versions.

## How NamespaceVersioning works

URL namespaces are a Django feature for organising URL patterns under a shared prefix or name, typically used to avoid name collisions between apps and to support reverse URL resolution. A namespace can be defined with an `app_name` and an `instance namespace` when including URL configurations.

NamespaceVersioning exploits this by treating the namespace of the matched URL as the version identifier. A project might define URL configurations such that requests to `/v1/books/` are routed through a namespace called `v1`, and requests to `/v2/books/` through a namespace called `v2`. The class inspects the resolved namespace of the request and sets `request.version` to that string—`"v1"` or `"v2"`.

A simplified illustration of the URL configuration:

```python
# urls.py
urlpatterns = [
    path("v1/", include("books.urls", namespace="v1")),
    path("v2/", include("books.urls", namespace="v2")),
]
```

Here the same set of view modules can be reused under different namespaces, and NamespaceVersioning reads the namespace to decide the version. The distinguishing characteristic is that the version is a property of how the URL configuration is structured, not of a captured path segment. The literal text in the path (`v1`, `v2`) is a convention; the framework keys off the namespace declaration.

This approach integrates naturally with Django's `reverse()` function and the `{% url %}` template tag, since reversing a namespaced URL automatically produces the correct versioned path. It also allows two versions of an API to share the same path pattern internally while differing only in namespace.

## How URLPathVersioning works

URLPathVersioning is more direct. It expects the version to appear as a named segment in the URL path itself, and it extracts that segment using a regular expression defined by the `versioning_class`. The class is configured with a `version_param` (the name of the URL keyword argument, conventionally `version`) and a pattern that matches the version.

A typical configuration:

```python
# settings.py
REST_FRAMEWORK = {
    "DEFAULT_VERSIONING_CLASS": "rest_framework.versioning.URLPathVersioning",
    "DEFAULT_VERSION": "v1",
    "ALLOWED_VERSIONS": ["v1", "v2"],
}
```

```python
# urls.py
urlpatterns = [
    path("<version>/books/", BookListView.as_view()),
]
```

When a request arrives at `/v1/books/`, the pattern captures `version="v1"`, and URLPathVersioning sets `request.version` to `"v1"`. Because the version is a captured keyword argument, the view function receives it as a normal parameter and can use it directly. This is often the most intuitive scheme for developers, since the version is visible in the URL and behaves like any other path variable.

## Key differences and trade-offs

The two schemes are closely related but differ in ways that affect design and debugging.

| Aspect | NamespaceVersioning | URLPathVersioning |
|---|---|---|
| Source of version | URL namespace | Captured path segment |
| Path structure | Version is part of the namespace wiring | Version is an explicit path parameter |
| Reverse resolution | Uses namespaced `reverse()` | Uses the `version` keyword argument |
| View signature | Version not passed as a URL kwarg | Version passed as a URL kwarg |
| Flexibility | Requires careful URL configuration | Simpler, more explicit routing |

NamespaceVersioning tends to be favoured when a project already organises URLs into namespaces, or when two versions share identical internal path structures and should be distinguished only by the outer namespace. It can be less obvious to newcomers because the version does not appear as an argument in the view signature; it is implicit in the URL configuration.

URLPathVersioning is more transparent: the version is a first-class part of the route, appears in the view's keyword arguments, and is easy to test and reverse. Its main cost is that every URL pattern must include the version segment, which can be repetitive and requires discipline to keep consistent across a large API.

Both schemes share the same limitations. Neither validates versions by itself unless `ALLOWED_VERSIONS` is set; without it, an unknown version may simply flow through to the view. Neither handles version negotiation based on headers or content type—those require `AcceptHeaderVersioning`. And both are inherently URL-based, so they cannot serve the same path with different versions depending on a request header, which some API designs prefer.

## Evidence and practical use

The behaviour of both classes is documented in DRF's official versioning guide and is observable in the framework's source code, where each class implements a `determine_version` method that returns the version string. Because DRF is open source and widely deployed, its versioning behaviour is stable and well understood rather than experimental.

In practice, many public APIs use path-based versioning (for example, a URL beginning with `/v1/` or `/api/v2/`), and URLPathVersioning is the DRF class most often recommended for that style. NamespaceVersioning appears in projects that already lean on Django namespaces for modular URL organisation. The choice is largely a matter of routing style and team convention rather than a difference in capability, since both ultimately populate `request.version` and let application code branch on it.

## Why it matters and what is debated

API versioning matters because clients—mobile apps, third-party integrations, internal services—cannot all be updated in lockstep with a server. A versioning scheme is the contract that lets the server change while old clients keep working. NamespaceVersioning and URLPathVersioning are the two most common ways DRF projects express that contract in the URL, and choosing between them shapes how routes are written, reversed and documented.

There is genuine disagreement in the wider API community about whether URLs should carry versions at all. Some architects argue that versioning belongs in media types or headers, keeping URLs stable and "cool"; others argue that visible, path-based versions are simpler, more cacheable and easier to debug. DRF supports both camps through its pluggable versioning classes, so the framework does not settle the debate. Within the URL-based camp, the choice between namespace and path is mostly stylistic: NamespaceVersioning is more implicit and configuration-driven, URLPathVersioning more explicit and self-documenting. Neither is universally correct, and many teams pick one and apply it consistently, since consistency matters more than the specific scheme.
