# Session Authentication in APIs

Session authentication is a method of identifying users to a web API by storing a server-side record of a logged-in user and giving the client a small identifier, usually a cookie, that references that record on each subsequent request. It is the oldest and most widely deployed approach to HTTP authentication, and it remains the default mechanism in Django REST Framework (DRF) because it reuses Django's built-in session framework, which web applications have relied on for decades.

## What Session Authentication Is

At its core, session authentication separates two concerns: proving who a user is (login) and remembering that proof (the session). When a user logs in with a username and password, the server verifies the credentials and then creates a session record stored on the server — typically in a database table, a cache, or a signed cookie. The server sends the client a session identifier (a long random string). On every later request, the client sends that identifier back, and the server looks it up to retrieve the associated user.

The identifier itself carries no user data. It is an opaque key, meaning the client cannot read or forge the user's identity from it; only the server can resolve it. This is the defining property that distinguishes session authentication from token-based schemes where the token may encode claims directly.

In HTTP, the identifier is normally transported as a cookie. Browsers automatically attach cookies matching the API's domain to every request, which makes session authentication transparent to front-end code: the developer does not have to manually attach credentials. That convenience is also the source of a well-known security concern, cross-site request forgery, discussed below.

## Context and History

Session authentication predates APIs as a distinct concept. It grew out of the server-rendered web, where each browser request returned a full HTML page. Because HTTP is stateless — the protocol has no memory between requests — early web applications needed some way to keep a user "logged in" across page loads. Cookies, introduced in the mid-1990s, plus server-side session stores, became the standard solution.

When web APIs emerged, they inherited this machinery. Django shipped a session framework early in its history, storing sessions in the database by default and offering alternatives such as cache and signed-cookie backends. Django REST Framework, built on top of Django, added `SessionAuthentication` as one of its default authentication classes so that an API could recognize users who had already logged into the same Django site. This made it natural to build an API alongside a traditional Django application and share a single login.

Session authentication is therefore best understood as the API-era continuation of a web-era pattern, not a purpose-built API design.

## How It Works in Django REST Framework

DRF's `SessionAuthentication` class is deliberately thin. On each incoming request it consults the request's session, which Django populates from the session cookie. If the session contains a valid user, the request is treated as authenticated as that user. If not, the request proceeds as anonymous.

A distinctive rule is CSRF enforcement. DRF's session authentication only enforces Django's cross-site request forgery protection for "unsafe" HTTP methods — `POST`, `PUT`, `PATCH`, and `DELETE`. For safe methods like `GET`, no CSRF check is applied, because reading data does not change server state. The reasoning: since browsers send cookies automatically, a malicious third-party site could otherwise trigger state-changing requests using the victim's session. Requiring a CSRF token, which the attacker's site cannot read, blocks that.

The practical flow is:

1. The client authenticates through a login view, establishing a session.
2. The server sets a session cookie.
3. The client sends the cookie on later API calls.
4. For unsafe methods, the client must also send a valid CSRF token, typically in a header such as `X-CSRFToken`.

A concrete example: a Django site with a DRF endpoint at `/api/orders/`. A logged-in browser user can `GET` their orders with no extra work. To `POST` a new order, the front-end JavaScript must read the CSRF token from a cookie or page and include it in the request header, or the request is rejected.

## Comparison with Other Authentication Schemes

Session authentication is one option among several, and its trade-offs become clear in comparison.

| Scheme | Credential | State location | Typical fit |
|---|---|---|---|
| Session | Cookie with opaque ID | Server | Same-site browser clients |
| Token | Opaque or signed token | Server or token itself | Mobile apps, third parties |
| JWT | Signed, self-contained token | Client (stateless) | Distributed services |

The central contrast is statefulness. Session authentication requires the server to store and look up session data, which means shared storage (a database or cache) is needed when multiple servers handle requests. Token and JWT schemes can avoid a lookup because the token itself carries verifiable claims, at the cost of harder revocation: a stolen session can be deleted server-side, whereas a self-contained token remains valid until it expires unless extra infrastructure is added.

Session authentication also binds naturally to browsers. It is awkward for native mobile apps, command-line tools, and third-party integrations, which do not manage cookies the way browsers do. For those clients, DRF offers token and other authentication classes.

## Security Considerations and Debates

The main risk specific to session authentication is cross-site request forgery (CSRF). Because cookies are sent automatically, an attacker can craft a page that causes a logged-in user's browser to submit a request to the API. DRF's CSRF enforcement exists precisely to close this gap, and disabling it without an alternative safeguard is a common and serious mistake.

A second concern is cross-site scripting (XSS). If an attacker can run script in the user's browser, they can read cookies or CSRF tokens and act as the user. Marking cookies `HttpOnly` prevents JavaScript from reading the session cookie itself, but it does not protect a CSRF token that must be readable by the front-end.

A recurring debate concerns single-page applications (SPAs) served from a different origin than the API. Cookies across origins raise issues of `SameSite` policy, CORS (Cross-Origin Resource Sharing) configuration, and whether to use cookies at all. Some teams adopt token or JWT schemes for SPAs to sidestep cookie complexity, while others keep sessions with careful `SameSite` and CSRF settings. There is no universal consensus; the right choice depends on the client types, hosting topology, and threat model.

## Why It Matters

Session authentication matters because it is the path of least resistance for the most common scenario: an API consumed by a browser client that already logs into the same Django site. It reuses mature, well-tested infrastructure, requires no new credential format, and benefits from Django's built-in protections when configured correctly. For internal tools, server-rendered applications with light JavaScript, and admin-style interfaces, it is often the simplest correct answer.

Its limitations define when to look elsewhere. When clients are mobile apps, third parties, or services distributed across many machines, the statefulness and browser coupling of sessions become liabilities, and token-based approaches tend to fit better. Understanding session authentication therefore means understanding not just how it works, but the specific conditions — same-site, cookie-capable, browser-based clients — under which it is the natural and appropriate choice.
