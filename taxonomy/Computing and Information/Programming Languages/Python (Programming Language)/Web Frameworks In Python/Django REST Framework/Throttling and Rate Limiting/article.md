# Throttling and Rate Limiting

Throttling and rate limiting are techniques for controlling how often a client may perform an action, typically by capping the number of requests allowed in a given period. In the context of Django REST Framework (DRF), a widely used toolkit for building web APIs in Python, throttling is a built-in feature that protects servers from excessive traffic, enforces fair use, and supports business rules such as limiting free-tier usage.

## What Throttling and Rate Limiting Are

Rate limiting sets a ceiling on request frequency: for example, an anonymous client might be permitted a fixed number of requests per minute, while an authenticated user gets a larger allowance. Throttling is the enforcement mechanism — when a client exceeds the limit, the server responds with an error (in DRF, HTTP 429 "Too Many Requests") rather than processing the request.

The two terms are often used interchangeably, but a useful distinction exists. Rate limiting is the policy: the rule that defines the allowed rate. Throttling is the practice of applying that policy, which may involve slowing responses, delaying them, or rejecting them outright. In DRF documentation and code, "throttling" is the preferred term for the framework's classes, even though they implement rate-limiting policy.

This matters because an API without limits is vulnerable to abuse, accidental overload, and resource exhaustion. A single misbehaving script or a misconfigured client can degrade service for everyone. Throttling is therefore both a reliability safeguard and a fairness mechanism.

## Context and History

Rate limiting predates web APIs. Network equipment has long used traffic shaping to manage bandwidth, and early web servers employed connection limits. As public APIs proliferated in the 2000s, providers needed ways to meter usage: Twitter, Google, and others introduced documented request quotas, often tied to API keys.

DRF emerged from the Django community in the late 2000s and became the dominant framework for building REST APIs in Python. Its throttling system was designed to be pluggable, mirroring the framework's authentication and permission architecture. Rather than hard-coding limits, DRF lets developers compose throttle classes and attach them to views or viewsets, a pattern consistent with Django's emphasis on reusable components.

The broader concept connects to related ideas: caching (storing responses to avoid recomputation), quotas (longer-term usage allowances), and backpressure (signalling clients to slow down). Throttling sits at the intersection of security, performance, and product design.

## How Throttling Works in Django REST Framework

DRF's throttling operates through throttle classes, each of which answers two questions: how to identify the client, and what rate applies. The framework checks throttles before the view logic runs, so a rejected request never reaches application code.

A throttle class typically implements a method to produce a unique cache key for the client and a method to determine the allowed rate. DRF ships with several built-in classes:

- **AnonRateThrottle** limits unauthenticated requests, identifying clients by IP address.
- **UserRateThrottle** limits authenticated requests, identifying clients by user ID.
- **ScopedRateThrottle** applies different rates to different parts of an API, using a "scope" attribute on the view.

Rates are expressed as strings such as a number followed by a period — for example, a per-second, per-minute, per-hour, or per-day allowance. DRF parses these strings into a rate object that tracks a history of request timestamps.

The default storage backend is Django's cache. Each request appends a timestamp to a list stored under the client's key; the throttle counts how many timestamps fall within the current window and compares that count to the limit. If the count exceeds the limit, the request is denied and the client must wait until older timestamps age out of the window. This is a sliding-window approach: the window moves with each request rather than resetting on a fixed clock boundary, which produces smoother enforcement than a fixed window.

Because state lives in the cache, the choice of cache backend matters. A local-memory cache works for a single server but fails to coordinate limits across multiple processes or machines. A shared cache such as Redis or Memcached allows consistent enforcement across a distributed deployment. This is a common source of confusion: developers testing locally may see correct behaviour, then find limits are effectively multiplied once the application scales horizontally.

## Key Types and Configuration

DRF allows throttling to be configured globally, per view, or per viewset. Global defaults are set in the settings module under a throttle configuration, specifying default rates for anonymous and authenticated users. Per-view configuration uses a throttle attribute listing the classes to apply, or a throttle scope for scoped throttling.

A representative configuration might set a modest default for anonymous users and a higher one for authenticated users, reflecting the greater accountability of logged-in clients. Scoped throttling is useful when different endpoints have different costs: a search endpoint that queries a large database might warrant a tighter limit than a simple lookup.

Custom throttle classes are common. A developer might identify clients by API key, by organisation, or by a combination of attributes, and might implement a different algorithm — for example, a token bucket, which allows short bursts up to a capacity while refilling steadily, or a leaky bucket, which smooths traffic to a constant rate. DRF's built-in sliding window is simple and adequate for many cases, but token-bucket logic is often preferred when occasional bursts are acceptable.

Throttling interacts with other DRF components. It runs alongside authentication and permissions, and its behaviour depends on whether a user is authenticated, since identity determines the cache key. It also interacts with caching of responses and with pagination, though these are separate concerns.

## Evidence, Applications, and Limitations

The practical evidence for throttling's value is largely operational: services that publish rate limits report fewer outages from traffic spikes and clearer expectations for integrators. Well-documented limits let client developers build retry logic with backoff — waiting progressively longer between attempts — rather than hammering a failing endpoint.

Common applications include:

- Protecting login and password-reset endpoints from brute-force attacks.
- Enforcing tiered pricing, where free accounts get lower limits than paid ones.
- Preventing scraping or bulk data extraction.
- Shielding expensive operations such as report generation or third-party API calls.

Limitations are real and worth stating. IP-based identification is unreliable behind proxies, shared networks, or NAT (network address translation), where many users share one address; conversely, a single user on a mobile network may change IP frequently. Throttling based on user ID is more stable but only applies to authenticated requests. Distributed deployments require a shared cache, adding infrastructure and a potential single point of failure. Finally, throttling is not a substitute for authentication, input validation, or capacity planning — it mitigates abuse but does not eliminate it.

There is also genuine debate about the right response to over-limit clients. Returning 429 with a retry hint is standard, but some providers prefer to degrade service (slower responses) rather than reject outright, and others argue that strict limits harm legitimate high-volume users. The choice depends on the product and its users.

## Why It Matters

Throttling and rate limiting are foundational to running a dependable API. They translate abstract concerns — fairness, security, cost control — into concrete, enforceable rules. In DRF, they are implemented as composable classes that fit the framework's design philosophy, making them approachable for developers while remaining extensible for complex needs.

Understanding them requires grasping both the policy (what rate is allowed) and the mechanism (how the framework counts and enforces). The most frequent misunderstandings concern cache backends, client identification, and the difference between short-term throttling and longer-term quotas. Getting these right is essential for any API expected to serve real traffic at scale.
