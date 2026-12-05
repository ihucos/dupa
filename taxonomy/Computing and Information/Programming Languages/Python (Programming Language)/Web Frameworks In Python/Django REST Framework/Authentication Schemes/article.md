# Authentication Schemes

An authentication scheme is a defined method by which a system verifies that a user, client, or service is who or what it claims to be, typically by exchanging and validating credentials. In the context of Django REST Framework (DRF), a widely used toolkit for building web APIs in Python, authentication schemes are pluggable classes that examine each incoming HTTP request, extract credentials, and attach an identity to the request so that permission checks and business logic can decide what the caller is allowed to do.

Authentication is distinct from authorization, though the two are frequently confused. Authentication answers "who are you?"; authorization answers "what may you do?" A scheme establishes identity, and a separate permission system decides access. Confusing the two leads to common security mistakes, such as assuming that a successfully authenticated user is automatically entitled to every resource.

## Context and history

Early web applications relied on server-side sessions: after a user logged in with a username and password, the server created a session record and sent the browser a cookie containing a session identifier. Each subsequent request carried the cookie, and the server looked up the session to recover the user. This approach works well for browser-based sites but fits APIs awkwardly, because API clients are often mobile apps, scripts, or other services that do not naturally manage cookies or share a browser's same-origin protections.

Representational State Transfer (REST) APIs therefore gravitated toward stateless authentication, in which each request carries enough information to be authenticated without the server storing per-user session state. Token-based schemes became common, and DRF was designed from the outset around this flexibility. Its authentication layer is deliberately modular: rather than hard-coding one method, DRF lets developers select or combine schemes per view or globally.

This design reflects a broader shift in the web ecosystem, from monolithic server-rendered sites toward distributed clients and service-to-service communication. The same period saw the emergence of standards such as OAuth 2.0 for delegated authorization and OpenID Connect for federated identity, which DRF can integrate through third-party packages.

## How authentication works in Django REST Framework

DRF processes authentication at the start of each request, before permissions are evaluated. The flow is roughly:

1. The framework iterates over a list of configured authentication classes.
2. Each class's `authenticate` method inspects the request — usually the `Authorization` header or a cookie — and either returns a two-tuple of `(user, auth)` or returns `None`.
3. The first class that returns a result wins; the request's `user` and `auth` attributes are set accordingly.
4. If no class succeeds and the view requires authentication, DRF raises an authentication failure, returning HTTP 401 Unauthorized (or 403 Forbidden in some configurations).

The `user` object is normally a Django user model instance, while `auth` holds scheme-specific data such as a token. The `WWW-Authenticate` response header, which tells clients which scheme to use, is derived from the first authentication class in the list — a detail that matters when mixing schemes.

A subtlety is that if the first class returns `None` rather than raising, later classes still get a chance. This "first match wins" behavior means ordering matters, and misconfiguration can silently disable a scheme.

## Common schemes

DRF ships with several built-in schemes and supports many others through packages.

- **BasicAuthentication**: sends a base64-encoded `username:password` pair in the `Authorization` header. It is simple but only safe over HTTPS, since credentials are merely encoded, not encrypted. It is suitable for testing or internal tools, not public APIs.
- **TokenAuthentication**: uses a long-lived random token stored in a database and sent in the header. It is simple and stateless from the client's perspective, but tokens do not expire by default and must be revoked manually.
- **SessionAuthentication**: reuses Django's session framework, which is convenient for browser-based clients and AJAX from a logged-in site. It relies on cookies and Django's cross-site request forgery (CSRF) protection.
- **RemoteUserAuthentication**: delegates to an upstream server (for example, a reverse proxy that has already authenticated the user) via a header such as `REMOTE_USER`.
- **JSON Web Token (JWT) authentication**, usually via third-party libraries: the server issues a signed token containing claims, and the client presents it. JWTs can be verified without a database lookup but require careful handling of expiry, revocation, and signing keys.

Each scheme trades off simplicity, security, and operational cost. Basic authentication is trivial to implement but exposes credentials; JWTs scale well but complicate revocation; session authentication is robust in browsers but awkward for third-party clients.

## Choosing and combining schemes

DRF allows multiple authentication classes to be active simultaneously, which is common in real deployments. A public API might accept JWT tokens for mobile clients and session cookies for its own web front end. Because classes are tried in order, developers typically list the most specific or preferred scheme first.

Selection depends on the client mix, threat model, and operational constraints:

- Browser-based front ends often favor session authentication for its CSRF protections and automatic cookie handling.
- Mobile and third-party clients usually prefer token or JWT schemes that avoid cookies.
- Internal service-to-service calls may use signed tokens, mutual TLS, or a shared secret.

A frequent pitfall is enabling a scheme globally without considering which views should accept it. DRF's per-view `authentication_classes` setting lets developers restrict schemes, and its default behavior — applying `DEFAULT_AUTHENTICATION_CLASSES` project-wide — can unintentionally expose endpoints if not reviewed.

## Evidence, security, and debate

The security of any scheme rests on properties that are well established in cryptography and web security. Credentials must be transmitted over encrypted channels (HTTPS/TLS); tokens must be unpredictable and stored securely; and secrets must be rotated. The OWASP (Open Web Application Security Project) guidance and standard references like RFC 6750, which defines how bearer tokens are used with OAuth 2.0, codify many of these expectations.

Several points are genuinely debated rather than settled:

- **Token lifetime and revocation.** Stateless tokens such as JWTs cannot be revoked individually without extra infrastructure (for example, a denylist), which reintroduces state. Proponents value scalability; critics argue that revocation is essential for security.
- **Where to store tokens.** Browser `localStorage` is convenient but vulnerable to cross-site scripting; HTTP-only cookies resist scripting but require CSRF defenses. There is no universally accepted best practice, and the right choice depends on the application.
- **Session versus stateless.** Some architects prefer sessions for their server-side control; others prefer stateless tokens for horizontal scaling. Both are defensible, and many systems use both.

It is also worth noting that authentication schemes only establish identity. They do not, by themselves, prevent an authenticated user from accessing resources they should not — that is the job of permissions and object-level checks, which in DRF are configured separately.

## Significance and practical guidance

Authentication schemes are the front door of any API. A well-chosen scheme protects user data, enables legitimate clients, and keeps the system maintainable; a poorly chosen one invites credential theft, token replay, or subtle authorization gaps. Because DRF treats authentication as a composable, per-request concern, developers can adapt to diverse clients without rewriting core logic.

Practical guidance that follows from the above includes: always use HTTPS; prefer short-lived tokens with a refresh mechanism over permanent ones; separate authentication from permission logic; test each scheme's failure modes (expired tokens, malformed headers, missing credentials); and document which scheme each endpoint expects. Where a scheme's security properties are uncertain or evolving, conservative choices — such as well-reviewed libraries and standard protocols — tend to age better than bespoke implementations.
