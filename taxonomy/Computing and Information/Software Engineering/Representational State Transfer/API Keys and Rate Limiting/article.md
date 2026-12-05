# API Keys and Rate Limiting

An API key is a secret token that a client presents to a server to identify itself when calling an application programming interface (API), while rate limiting is the practice of restricting how many requests a client may make in a given period. Together they form the basic access-control and traffic-management layer of most public web APIs, and they are central to how providers authenticate callers, meter usage, protect infrastructure, and charge for service.

## What API Keys Are

An API key is typically a long, randomly generated string — for example, a hexadecimal or base64 sequence — issued by a service provider to a specific developer, application, or project. The client includes it with each request, usually in an HTTP header such as `Authorization` or a custom header, or as a query parameter in the URL. The server looks the key up in a store, checks whether it is valid and enabled, and associates the request with the account that owns it.

The key serves two related but distinct purposes. First, it is an identifier: it tells the server who is calling, which enables per-account quotas, billing, and logging. Second, it is a weak credential: possession of the key is treated as proof that the caller is authorised. Because the key is a bearer token — anyone holding it can use it — it must be kept secret and transmitted only over encrypted connections such as HTTPS.

API keys are usually distinguished from other authentication mechanisms. OAuth access tokens are also bearer credentials, but they are typically short-lived, scoped to specific permissions, and issued through an authorisation flow on behalf of a user. API keys are generally long-lived, tied to a project rather than a person, and carry broad permissions within that project. Session cookies serve a similar role for browser-based applications. The distinction matters because it shapes what an attacker can do if a credential leaks.

## Why They Exist

Early web APIs in the 2000s were often open, and providers quickly discovered the consequences: scrapers, abusive clients, and accidental loops could consume disproportionate server capacity. Issuing keys gave providers a way to identify callers, revoke abusive ones, and enforce fair use. As APIs became commercial products, keys also became the basis for metering and tiered pricing — free tiers with low limits, paid tiers with higher ones.

The rise of API keys parallels the growth of REST (Representational State Transfer), an architectural style in which clients make stateless HTTP requests to resources identified by URLs. Because REST is stateless, each request must carry whatever credentials it needs; there is no server-side session to lean on. A key in a header is a natural fit for that constraint, which is one reason keys became the default authentication pattern for REST APIs.

## How Rate Limiting Works

Rate limiting constrains the number of requests a client may make within a time window. A common formulation is "N requests per minute" or "N requests per second," applied per key, per IP address, or per account. When a client exceeds the limit, the server rejects further requests, usually with the HTTP status code 429 (Too Many Requests), sometimes including a `Retry-After` header telling the client how long to wait.

Several algorithms implement this:

- **Fixed window:** the server counts requests in discrete intervals, such as each calendar minute, and resets the counter at the boundary. Simple, but allows bursts at the edges of windows.
- **Sliding window:** the window moves continuously, smoothing out boundary bursts at the cost of more bookkeeping.
- **Token bucket:** the server maintains a bucket that refills at a steady rate; each request consumes a token. This permits short bursts up to the bucket size while enforcing a long-run average.
- **Leaky bucket:** requests enter a queue that drains at a fixed rate, enforcing a strictly smooth output.

Token bucket and leaky bucket are widely used because they tolerate legitimate bursts — for example, a client that fires several requests at once when a page loads — while still capping sustained load. Limits can also be tiered: a provider might allow a few requests per second for interactive use and a higher batch allowance for bulk operations, or weight different endpoints differently so that an expensive query costs more than a cheap one.

Rate limiting is related to but distinct from throttling, which may slow responses rather than reject them, and from quotas, which cap total usage over a long period such as a month. In practice, providers often combine all three.

## Types and Variations

API keys vary in form and scope. Some are single strings with no embedded structure; others encode a public identifier plus a secret, or carry a prefix that identifies the environment (for example, a test key versus a live key). Some providers issue keys per application, others per user, and some allow multiple keys per account so that a leaked key can be rotated without disrupting other integrations.

Rate limits vary along similar axes. They may be enforced globally across a provider's infrastructure or locally per data centre, which means a client's effective limit can differ from the published one. Limits may apply per key, per IP, per user, or per organisation. Some APIs publish their limits openly; others keep them internal to deter gaming. Cloud providers, payment processors, mapping services, and social platforms all operate some variant of this model, and the specific numbers differ widely by service and pricing tier.

## Evidence, Applications, and Failure Modes

The effectiveness of these mechanisms is well established in operational practice: rate limits demonstrably contain accidental loops, blunt credential-stuffing and scraping attempts, and keep one tenant's traffic from degrading service for others. API keys make usage visible and attributable, which supports billing, analytics, and abuse investigation.

Their weaknesses are equally well known. API keys are frequently leaked — committed to public code repositories, embedded in client-side JavaScript, or exposed in logs and screenshots. Because keys are bearer credentials, a leaked key grants full access until it is revoked. Security guidance therefore treats API keys as suitable for identifying a project and enforcing quotas, but not as a substitute for user-level authentication or fine-grained authorisation. For actions affecting a user's data or money, OAuth or signed requests are preferred.

Rate limiting also has trade-offs. Limits that are too tight frustrate legitimate integrators and push them toward workarounds; limits that are too loose fail to protect the service. Distributed clients behind a shared IP address — such as users of a corporate network or a mobile carrier — can be penalised collectively, while attackers can evade per-IP limits by rotating addresses. This has driven interest in more adaptive approaches that distinguish abusive patterns from ordinary bursts.

## Debates and Limitations

Several questions remain contested. Whether API keys should be considered authentication at all is debated: some security practitioners argue they are identifiers that happen to be secret, and that treating them as strong authentication encourages poor practice. Providers disagree about transparency — publishing exact limits helps developers build reliable clients but also helps abusers calibrate. Enforcement location is another open question: edge-level limiting is cheap and fast but coarse, while application-level limiting is precise but adds load.

There is also genuine uncertainty about optimal design. No single rate-limiting algorithm is best in all cases; the choice depends on traffic shape, cost of a request, and how much burst tolerance is acceptable. Similarly, the right balance between strictness and developer friendliness is a product decision as much as a technical one, and different providers reach different conclusions. What is not disputed is that some combination of identification and traffic control is necessary for any API exposed to the public internet.
