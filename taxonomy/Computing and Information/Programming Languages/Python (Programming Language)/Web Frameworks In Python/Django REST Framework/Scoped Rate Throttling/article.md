# Scoped Rate Throttling

Scoped rate throttling is a mechanism in the Django REST Framework (DRF) that limits how often a client may call a particular group of API endpoints, where the limit is defined per named "scope" rather than applied uniformly across the whole API. It matters because real APIs expose operations of very different cost and sensitivity — a cheap status check, an expensive report generation, a login attempt — and a single global limit cannot protect them appropriately.

## Context and Background

Django REST Framework is a toolkit for building web APIs on top of Django, the widely used Python web framework. Because APIs are consumed by scripts, mobile apps and third parties rather than only by human browsers, they are especially exposed to abuse: a single client can issue thousands of requests per second, whether by accident (a retry loop) or deliberately (credential stuffing, scraping). Rate limiting, also called throttling, is the standard defence.

DRF ships a throttling subsystem as one of its built-in authentication-adjacent features. Earlier and simpler throttles apply one rate to everything: for example, "anonymous users get 100 requests per day, authenticated users get 1,000." That is coarse. Scoped throttling was introduced to let developers attach different rates to different parts of an API while still using the same throttle class and the same configuration surface. The idea is borrowed from the broader practice, common in API gateways and web servers, of tiered or per-route limits.

## How Scoped Throttling Works

The core class is `ScopedRateThrottle`. Unlike a plain throttle, it does not carry a fixed rate in its own definition. Instead, at request time it inspects the view being called for an attribute named `throttle_scope`, a short string such as `"login"` or `"reports"`. It then looks up that string in a settings dictionary, conventionally called `DEFAULT_THROTTLE_RATES`, which maps scope names to rate strings.

A rate string has the form `number/period`, for example `"5/min"` or `"1000/day"`. DRF parses this into a count and an interval, then uses a cache backend to count requests. The counting key typically combines the scope with an identifier for the client — the authenticated user's ID, or the client's IP address for anonymous requests. When the count for the current window exceeds the allowed number, DRF raises a `Throttled` exception, which the framework turns into an HTTP 429 ("Too Many Requests") response, usually with a `Retry-After` header telling the client when it may try again.

Two details matter for correctness. First, the throttle relies on Django's cache framework; if the cache is a per-process in-memory cache, limits are enforced separately by each worker process, so the effective global limit is higher than configured. A shared cache such as Redis or Memcached is therefore the normal choice in production. Second, because the scope is read from the view, the same class can be reused across many views with no per-view code beyond setting the attribute.

## Scopes, Views and Configuration

A scope is simply a name that ties a view to a rate. In a class-based view the developer sets `throttle_scope` as a class attribute and includes `ScopedRateThrottle` in the `throttle_classes` list:

```python
class LoginView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"
```

The matching configuration lives in settings:

```python
REST_FRAMEWORK = {
    "DEFAULT_THROTTLE_RATES": {
        "login": "5/min",
        "reports": "20/hour",
        "signup": "10/day",
    }
}
```

Several views may share one scope, so a limit can be applied to a logical group of endpoints rather than a single URL. DRF also provides `AnonRateThrottle` and `UserRateThrottle`, which use fixed `anon` and `user` scopes and are often combined with scoped throttles: a global baseline plus tighter limits on sensitive operations. Throttles can be applied globally through `DEFAULT_THROTTLE_CLASSES` or per view.

## Distinguishing Throttling from Related Concepts

Scoped throttling is easily confused with neighbouring ideas, and the differences are practical rather than academic.

- **Throttling versus permissions.** Permissions decide *whether* a request is allowed at all, based on identity or role. Throttling decides *how often* an otherwise permitted request may occur. A user can be fully authorised and still be throttled.
- **Throttling versus authentication.** DRF identifies the client through the authentication layer; scoped throttling uses that identity to build its cache key. Anonymous users are usually keyed by IP address, which is imperfect because many users can share one address behind a proxy or NAT.
- **Throttling versus caching.** Caching avoids recomputing a response; throttling refuses to serve it. They are complementary.
- **Scoped versus non-scoped throttling.** The distinction is only where the rate comes from: a fixed attribute on the class, or a lookup keyed by a name declared on the view.

## Applications and Examples

Scoped throttling is most valuable where endpoints differ sharply in cost or risk:

- **Authentication endpoints.** Login, password-reset and one-time-code endpoints get low limits (a few attempts per minute) to slow brute-force and credential-stuffing attacks. This is one of the most common uses.
- **Account creation.** Signup and invitation endpoints are limited per day to deter automated account farming and spam.
- **Expensive computation.** Report generation, exports, search over large datasets or calls that hit a third-party paid service are throttled so one client cannot exhaust shared resources.
- **Write operations.** Posting comments or messages may be limited to reduce spam while reads remain comparatively open.
- **Public data endpoints.** Scraping-prone endpoints can be limited per IP while authenticated partners receive a higher scope.

Because scopes are just strings, teams can define a small vocabulary — `login`, `signup`, `read`, `write`, `export` — and reuse it across an API, which keeps rate policy in one settings block instead of scattered through view code.

## Limitations, Uncertainty and Debate

Scoped throttling is a useful but blunt instrument, and practitioners disagree about how much it should be relied upon.

The default counting strategy is a *fixed window*: requests are counted within discrete intervals, so a client can burst up to the limit at the end of one window and again at the start of the next, briefly exceeding the intended average. DRF's built-in throttles do not implement sliding windows or token buckets, so smoother limiting usually requires a custom throttle class or an external gateway.

Identity is another weak point. IP-based keys misbehave behind shared proxies, and DRF does not trust `X-Forwarded-For` by default, so correct client identification depends on deployment configuration. Throttling is also not a substitute for proper authentication, authorisation, input validation or infrastructure-level defences such as a reverse proxy or CDN rate limiter; it is one layer among several. Finally, whether to throttle at the application layer at all is debated — some architects argue that limits belong in the gateway or load balancer, where they can be enforced before requests reach Python workers, while others value DRF's scopes for their simplicity and their ability to key on the authenticated user rather than the network address.

The honest summary is that scoped rate throttling solves a specific, common problem — applying different, named limits to different endpoints using one reusable class — cleanly and with little code, while leaving harder problems like precise burst control and reliable client identification to configuration and surrounding infrastructure.
