# API Versioning Schemes

API versioning schemes are the conventions by which an application programming interface — a defined contract through which one piece of software calls another — signals which revision of that contract a client is using. Because clients and servers are typically deployed independently, a stable scheme for introducing change without breaking existing callers is one of the central design decisions in any long-lived web API, including those built with Django REST Framework (DRF).

## What Versioning Solves

An API is a promise: send a request in a particular shape and receive a response in a particular shape. Over time, requirements change. A field may need renaming, a data type may need to tighten, an endpoint may need to be retired. If the server simply changes behaviour, every existing client breaks at once — a condition known as a breaking change. Versioning is the mechanism that lets a provider evolve the contract while allowing older clients to keep working against the older behaviour for a transitional period.

Not every change requires a new version. Additive changes — a new optional request field, a new response property that clients can ignore — are generally backward compatible and can ship within the same version. Breaking changes are the ones that force the question: removing or renaming a field, changing a type, altering validation rules, changing authentication requirements, or changing the meaning of an existing value. The versioning scheme is essentially a policy for how those breaking changes are announced and routed.

## Where Versioning Sits in the Request

A versioning scheme has two halves: how the client states a version, and how the server resolves that statement to a set of behaviour. The client-side half is the visible convention — a URL prefix, a header, a query parameter. The server-side half is the dispatch: reading the request, determining a version, and selecting the appropriate serializer, view logic, or response shape.

In Django REST Framework this is formalised through a versioning class and a versioning scheme setting. The framework exposes the resolved version on the request object, so view code can branch on it. DRF also provides a versioned request proxy that can select a different serializer per version, which keeps version-specific differences close to the code that defines them rather than scattered through conditional statements. The framework's default is no versioning at all, which is a deliberate choice: versioning adds complexity, and DRF leaves the decision to the API author.

## The Main Schemes

Four conventions dominate practice.

**URI path versioning** places the version in the URL, as in `/api/v1/orders/`. It is the most common approach because it is explicit, visible in logs and documentation, trivially cacheable, and easy to test in a browser. Its drawback is that the version becomes part of the resource identity, so the same logical resource has multiple canonical addresses, and purists argue this conflicts with the idea that a URI should identify a thing rather than a representation of it.

**Query parameter versioning** appends the version to the query string, as in `/api/orders/?version=1`. It is simple and keeps the path clean, but it is easy to omit accidentally, and some caches and intermediaries handle query strings less predictably than paths.

**Custom header versioning** sends the version in a bespoke header, such as `X-API-Version: 1`. This keeps URLs stable and treats versioning as metadata about the request rather than part of the resource name. The cost is discoverability: a client cannot see the version by looking at the URL, and debugging requires inspecting headers.

**Media type (content negotiation) versioning** encodes the version in the `Accept` header, for example `Accept: application/vnd.example.v1+json`. This is the most theoretically aligned with HTTP semantics, since it treats different versions as different representations of the same resource. In practice it is the least used, because it is harder for clients to construct, harder to test manually, and poorly supported by some tooling.

| Scheme | Example | Visibility | Common in practice |
|---|---|---|---|
| URI path | `/api/v1/orders/` | High | Very common |
| Query parameter | `/api/orders/?version=1` | Medium | Occasional |
| Custom header | `X-API-Version: 1` | Low | Occasional |
| Media type | `Accept: application/vnd.example.v1+json` | Low | Rare |

A related distinction is between **explicit versioning**, where the client always names a version, and **implicit versioning**, where the server assumes a default when none is given. Implicit defaults are convenient but create a hidden dependency: when the default eventually moves, clients that never specified a version change behaviour without warning. Many providers therefore treat an unspecified version as pinned to the oldest supported one rather than the newest.

## Versioning Strategy Beyond the Scheme

Choosing where to put the version number is only the surface. The deeper question is what a version *means*. Two broad strategies exist.

Under **point-in-time versioning**, each version is a frozen snapshot of the whole API. A client on version 2 gets exactly the version 2 contract, and version 3 is a separate, parallel surface. This is simple to reason about and easy to retire wholesale, but it multiplies maintenance: every fix may need to be applied to several live versions.

Under **per-resource or evolutionary versioning**, versions are tracked at a finer grain, and changes are additive wherever possible, with deprecation used to phase out old behaviour gradually. This reduces duplication but demands discipline and good deprecation tooling. In practice most large APIs blend the two: a coarse version number for major breaks, plus additive change and deprecation within each version.

Deprecation is the companion of versioning. A version is rarely removed abruptly; providers announce an end-of-life date, often signalling it through response headers or documentation, and monitor traffic to confirm that clients have migrated. The tension is that keeping old versions alive indefinitely is expensive, while retiring them too quickly punishes slow-moving clients.

## Evidence and Practice

The evidence about versioning is largely observational rather than experimental: it comes from the accumulated experience of API providers rather than controlled studies. What is well established is that URI path versioning dominates public web APIs, that media type versioning is rare despite its theoretical appeal, and that most breaking-change pain arises not from the choice of scheme but from weak deprecation and communication.

Within the Python and Django REST Framework ecosystem, the practical picture is that DRF supplies the machinery — versioning classes, per-version serializer selection, the resolved version on the request — while leaving the policy to the developer. This matches a broader pattern in web frameworks: they standardise the mechanism and expect the team to decide the convention. Teams that adopt DRF's versioning hooks early tend to find migration easier than teams that retrofit versioning after clients are already in production, because retrofitting usually forces a disruptive change to existing URLs or headers.

## Debates and Limitations

Several genuine disagreements persist. The strongest is whether versioning should exist in the URL at all. Proponents of URI versioning value its transparency and cache-friendliness; critics argue it conflates identity with representation and that HTTP already provides content negotiation for exactly this purpose. Neither side has settled the question, and the choice often reflects organisational preference as much as technical merit.

A second debate concerns how many versions to support concurrently and for how long. There is no universal answer; it depends on client populations, contract obligations, and maintenance capacity. Providers with many third-party integrators tend to keep versions alive longer than those with a single first-party client.

A common misunderstanding is that versioning is free. Every supported version is code that must be tested, documented, secured, and eventually retired. A versioning scheme that is too granular fragments effort; one that is too coarse forces large, risky jumps. The practical lesson from the field is that the cheapest breaking change is the one avoided by designing for additive evolution in the first place, and that versioning is best treated as a last resort for genuine incompatibilities rather than a routine part of every release.
