# Versioning Strategies

Versioning strategies are the conventions and mechanisms by which an application programming interface (API) exposes multiple, incompatible versions of itself at the same time so that existing clients keep working while newer clients gain new capabilities. In the context of Django REST Framework (DRF), a widely used toolkit for building web APIs in Python, versioning is a built-in feature that lets a single codebase serve several API generations. It matters because changing an API is easy, but changing it without breaking the software that already depends on it is one of the hardest problems in long-lived web services.

## What Versioning Solves

An API is a contract: clients agree to send particular requests and expect particular responses. When a provider changes a field name, removes an endpoint, alters a data type, or changes authentication, any client relying on the old behaviour may fail. Versioning is the practice of declaring that a breaking change belongs to a *new* version while the *old* version continues to behave as before.

The distinction between breaking and non-breaking changes is central. Adding a new optional field, or a new endpoint, is generally backward compatible and needs no new version. Renaming a field, changing a value's meaning, tightening validation, or deleting an endpoint is breaking and usually does. Versioning is therefore not about every release; it is about managing the moments when the contract genuinely changes.

In DRF, versioning concerns how the framework determines which version a given request is asking for. DRF does not automatically fork your code into separate implementations. Instead it provides a `request.version` value and a `request.versioning_scheme`, and leaves it to the developer to branch behaviour on that value. This is an important design choice: DRF supplies the *identification* machinery, not the *implementation* of multiple versions.

## The Main Strategies

DRF ships several versioning classes, each corresponding to a way of carrying the version in the request.

**URL path versioning** places the version in the URL, for example `/api/v1/orders/`. It is the most visible and most common approach. Because the version is in the path, it is easy to route, easy to cache, easy to read in logs, and easy to test in a browser. Its cost is that URLs proliferate and that clients must change their base URL to upgrade.

**Query parameter versioning** carries the version as a query string, such as `/api/orders/?version=1`. It keeps the path stable and is simple to implement, but it can be overlooked in documentation and can interact awkwardly with caching.

**Accept header versioning** puts the version in the HTTP `Accept` header via a media type, for example `Accept: application/json; version=1.0`. This is often described as the most "RESTful" approach because it treats the version as part of content negotiation rather than as part of the resource identity. In practice it is harder to discover, harder to test casually, and less transparent in logs.

**Host name (or namespace) versioning** encodes the version in the domain, such as `v1.example.com`. It cleanly separates deployments and can route to entirely different backends, but it requires DNS and certificate management and is heavier than most projects need.

**Custom versioning** lets a project define its own class, deriving from DRF's base versioning class, when none of the built-ins fit. This is used, for instance, when a version is embedded in a custom header or derived from a client identifier.

The choice among these is a genuine trade-off, not a matter of one being objectively correct. URL path versioning dominates in practice because its explicitness reduces support burden; header versioning appeals to teams that prize protocol purity.

## How DRF Implements Versioning

DRF applies versioning at the point of request parsing, before the view's handler runs. The configured versioning class inspects the incoming request and returns a version identifier — typically a string — which DRF stores on `request.version`. The default version is also configurable, so that requests that specify no version still resolve to a defined behaviour rather than failing unpredictably.

Two settings govern this at the project level: the default versioning class and the default version string. These can be set globally and overridden per view. A view can also declare that versioning is not applied, or restrict which versions it accepts.

The framework's `determine_version` method is the extension point. A custom scheme overrides it to extract a version from wherever the project has chosen to put it. DRF also exposes the scheme itself on the request, which lets code ask which strategy is in effect.

A crucial consequence is that DRF imposes no structure on how you *use* the version. A developer might branch inside a serializer, choose a different serializer class per version, route to a different view, or maintain separate URL configurations. Common patterns include selecting a serializer class based on `request.version`, and versioning the serializer rather than the view so that response shape changes are isolated.

## Practical Patterns and Examples

A frequent pattern is serializer switching. A view defines a mapping from version to serializer class and selects the appropriate one at request time. When the response schema changes between versions, only the serializer differs; the view logic stays shared. This keeps duplication low.

Another pattern is URL-level separation, where `urls.py` includes distinct route modules for each version. This is blunt but very clear, and it makes it easy to eventually retire an old version by deleting its routes.

A third pattern is deprecation signalling. Because DRF exposes the resolved version, a project can add response headers warning that a version is deprecated, or log which versions clients are using. This data is what makes it possible to decide when an old version can safely be removed.

Concrete example: an orders API returns `{"total": 100}` in version 1 and later needs to return `{"total": 100, "currency": "USD"}`. Adding `currency` is backward compatible and needs no new version. But if the team instead decides to rename `total` to `amount`, that is breaking, and a version 2 serializer is introduced while version 1 continues to emit `total`. Clients migrate at their own pace.

## Evidence, Trade-offs and Debate

The evidence about versioning practice is largely observational rather than experimental: it comes from API documentation, provider style guides, and the accumulated experience of maintainers. There is no controlled study establishing that one strategy produces better outcomes. What is well established is that unversioned breaking changes cause client breakage, and that providers who version must still eventually deprecate old versions or carry them indefinitely.

Several debates are genuine. One is whether to version at all: some argue that careful, additive-only evolution avoids the need, and that versioning encourages laziness about compatibility. Others counter that real products inevitably need breaking changes, and that refusing to version merely hides the breakage. Another debate concerns granularity — versioning the whole API versus individual resources — and whether a version number should track the API's public contract or the underlying implementation.

A common misunderstanding is that DRF's versioning automatically maintains old behaviour. It does not. DRF identifies the requested version; preserving old behaviour is entirely the developer's responsibility. Teams that configure a versioning class and assume the framework handles compatibility are surprised when old clients break anyway.

There is also tension between versioning and other concerns such as caching, documentation, and testing. Header-based versions can fragment caches; multiple live versions multiply the test matrix; and documentation tools must present each version accurately. These costs are real and are the main reason many teams limit themselves to a small number of concurrent versions and set a deprecation policy from the start.

## Why It Matters

Versioning strategy is a long-term commitment, not a configuration detail. The choice made early shapes how easily a service can evolve, how much duplication it accumulates, and how painful client migrations become. A provider that versions explicitly and deprecates deliberately can change its contract without stranding users; one that does not tends to accumulate either frozen, unchangeable endpoints or a trail of quietly broken integrations.

For DRF specifically, versioning is a small, composable feature that fits the framework's general philosophy: it supplies well-defined hooks and leaves policy to the developer. Understanding that division — DRF identifies the version, you decide what it means — is the key to using it well. The durable lesson is that versioning is a communication and lifecycle practice as much as a technical one, and the strategy matters less than applying it consistently and retiring versions on a published schedule.
