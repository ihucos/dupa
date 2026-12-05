# Token Authentication

Token authentication is a method of verifying a client's identity in which the server issues a signed or otherwise verifiable string — the *token* — after an initial credential check, and the client presents that token on subsequent requests instead of resending a username and password. In the context of Django REST Framework (DRF), a widely used toolkit for building web APIs in Python, token authentication is a built-in scheme that lets stateless HTTP requests carry proof of identity, and it is one of the foundational patterns for securing APIs that serve mobile apps, single-page applications, and machine-to-machine clients.

## Definition and Context

Authentication answers the question "who is making this request?" and is distinct from *authorization*, which answers "is this identity allowed to do this?" Token authentication addresses the first question by exchanging long-lived credentials for a shorter, reusable artifact.

The idea predates DRF. HTTP is a stateless protocol: each request arrives without memory of the previous one. Early web applications solved this with server-side sessions and cookies, where the browser stores a session identifier and the server looks up the associated user in a database or cache. That model works well for traditional browser-based sites but is awkward for APIs consumed by native mobile apps, third-party services, or clients that cannot easily manage cookies. Tokens emerged as a portable alternative: the client stores the token itself and attaches it to each request, and the server validates it without necessarily maintaining per-request session state.

DRF provides token authentication as an optional application, historically called `rest_framework.authtoken`. It is deliberately simple compared with more elaborate schemes, and understanding it clarifies the broader landscape of API authentication.

## How Token Authentication Works

The typical flow has three phases.

First, the client authenticates once by sending credentials — usually a username and password — to a dedicated endpoint. DRF's built-in view for this is `ObtainAuthToken`, which is conventionally mapped to a URL such as `/api-token-auth/`. If the credentials are valid, the server creates or retrieves a token record for that user and returns the token string in the response body.

Second, the client stores the token. On a mobile device this might be secure device storage; in a browser it might be memory or local storage, each with different security trade-offs. The token is a secret and should be treated like a password.

Third, the client includes the token in the `Authorization` header of every subsequent request, using a scheme keyword followed by the token:

```
Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b
```

On the server, DRF's `TokenAuthentication` class reads that header, looks up the token in the database, and, if it matches, attaches the corresponding user to the request object. Views and permission classes then use that user for authorization decisions. If the header is missing, malformed, or the token is unknown, the request is treated as unauthenticated and typically rejected with HTTP 401 Unauthorized (or 403 Forbidden, depending on configuration).

The mechanism is therefore *stateful on the server side*: the token must exist in a database table. This is a key distinction from self-contained tokens discussed below.

## Key Types and Variants

Token authentication in DRF sits within a family of related approaches, and comparing them clarifies its position.

| Scheme | Where identity lives | Server state | Typical use |
|---|---|---|---|
| Session/cookie | Server session store | Yes | Browser apps |
| DRF TokenAuthentication | Database token table | Yes | Simple APIs, internal services |
| JWT (JSON Web Token) | Signed token payload | Often no | Distributed systems, microservices |
| OAuth 2.0 access tokens | Authorization server | Varies | Third-party delegated access |

DRF's built-in token is an opaque, randomly generated string stored in a database. Because it carries no information itself, the server must look it up every time. JSON Web Tokens (JWTs), by contrast, are *self-contained*: the token encodes claims (such as user ID and expiry) and is cryptographically signed, so a server can verify it without a database lookup. This makes JWTs convenient in systems with many services, at the cost of harder revocation — a signed token remains valid until it expires unless the issuer maintains a blocklist.

OAuth 2.0 is a broader framework for *delegated* authorization, where a user grants a third-party application limited access without sharing a password. Its access tokens are conceptually similar to DRF tokens but are issued through a more complex, standardized flow.

## Evidence and Applications

Token authentication is used wherever an API must serve clients that are not traditional browsers. Common cases include:

- **Mobile applications**, which authenticate once and then attach a token to each API call.
- **Single-page applications** that call a backend API, though these often prefer cookie-based or JWT schemes for reasons discussed below.
- **Server-to-server integrations**, where a long-lived token represents a service account.
- **Command-line tools and scripts** that need programmatic access to an API.

Its popularity in DRF tutorials and documentation reflects its pedagogical clarity: it demonstrates the core idea of exchanging credentials for a reusable artifact with minimal machinery. It is also easy to inspect and debug, since the token is a plain string in a database row.

The evidence that a scheme "works" is largely operational: does it correctly reject requests without a valid token, does it resist theft and replay, and does it scale? DRF's built-in scheme is well understood and widely deployed, but its security properties depend heavily on transport encryption (HTTPS), token storage practices on the client, and how tokens are issued and revoked.

## Limitations and Debates

Several genuine limitations and areas of disagreement surround token authentication.

**Tokens are long-lived by default.** DRF's built-in token does not expire unless the developer adds expiry logic. A stolen token can be used indefinitely until it is manually revoked. This contrasts with short-lived JWTs or OAuth access tokens paired with refresh tokens.

**Revocation requires server state.** Because the token lives in a database, revoking access means deleting the row. This is straightforward but means the scheme cannot be fully stateless, which matters at large scale.

**One token per user, historically.** The original DRF implementation associates a single token with each user. Logging in on a second device either reuses the same token or requires custom logic to issue multiple tokens. Later versions and third-party packages added support for multiple tokens, but the default remains minimal.

**Storage and transmission risks.** If a token is stored in browser local storage, it is vulnerable to cross-site scripting (XSS) attacks that read it. If sent over plain HTTP, it can be intercepted. Best practice requires HTTPS and careful client-side handling.

**Comparison with sessions is contested.** Some developers argue that for browser-based applications, HttpOnly cookies with session authentication are safer because JavaScript cannot read them, reducing XSS exposure. Others prefer tokens for their portability across client types. There is no universal winner; the right choice depends on the client, the threat model, and operational constraints.

**JWT versus opaque tokens** is an ongoing debate. JWTs avoid database lookups and suit distributed architectures, but their statelessness complicates revocation and they are easy to misuse (for example, by trusting an unsigned or poorly validated token). Opaque tokens like DRF's are simpler to reason about and revoke but require a lookup per request.

## Significance and Connections

Token authentication matters because it is the bridge between a user's one-time login and the many stateless requests that follow. It makes APIs usable by clients that cannot hold sessions, and it underpins the modern pattern of separating a frontend from a backend service.

Understanding it also clarifies neighboring concepts. *Authentication* establishes identity; *authorization* and *permissions* decide what that identity may do. *Session authentication* is the browser-centric alternative. *JWT* and *OAuth 2.0* are more elaborate schemes built on similar principles of exchanging credentials for a bearer artifact. In DRF specifically, token authentication interacts with the framework's permission classes, throttling, and view-level configuration, forming one layer of a layered security model.

The broader lesson is that no single authentication scheme is universally correct. Token authentication's simplicity is both its strength — easy to implement, inspect, and teach — and its weakness, since production systems usually need to add expiry, rotation, multi-device support, and transport security on top of the basic mechanism.
