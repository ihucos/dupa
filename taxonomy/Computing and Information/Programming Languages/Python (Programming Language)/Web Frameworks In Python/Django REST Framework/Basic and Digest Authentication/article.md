# Basic and Digest Authentication

Basic and digest authentication are two standard mechanisms defined by the HTTP protocol for a client to prove its identity to a server by presenting a username and password. They matter because HTTP is stateless and carries no inherent notion of a logged-in user, so almost every web framework — including Django REST Framework (DRF), where both schemes are built in — must rely on some convention like these to authenticate API requests.

## The problem HTTP authentication solves

The Hypertext Transfer Protocol (HTTP) is a request–response protocol: a client sends a request, a server returns a response, and the connection may then be forgotten. Nothing in that exchange inherently identifies the caller. To let servers protect resources, HTTP defines a framework in which a server can *challenge* a client for credentials and a client can *respond*. The challenge arrives in a `WWW-Authenticate` response header, and the response arrives in an `Authorization` request header. Basic and digest are two values of that scheme parameter — the two oldest and most widely implemented — alongside later schemes such as Bearer tokens and OAuth-based flows.

Both schemes authenticate a *user* (a claimed identity plus a shared secret), not a *message* or a *session*. That distinction matters for understanding their security properties and their role in REST APIs.

## How basic authentication works

Basic authentication is deliberately simple. When an unauthenticated request reaches a protected resource, the server replies with status `401 Unauthorized` and a header such as `WWW-Authenticate: Basic realm="example"`. The `realm` is a human-readable label grouping the protected resources. The client then resends the request with an `Authorization` header whose value is the word `Basic` followed by the username and password joined by a colon and encoded in Base64.

Base64 is an encoding, not encryption: it maps binary data to printable characters and is trivially reversible. For example, the pair `alice:secret` becomes a short string of letters and digits that anyone can decode. The credentials are therefore sent in effectively plaintext on every request. Basic authentication is safe only when the entire connection is protected by transport-layer security — HTTPS/TLS — which encrypts the channel. Even then, the credentials are exposed to the server and to anything that terminates TLS, and they are replayed on every request.

A further consequence is that Basic has no built-in logout. Because the client typically caches and automatically resends the header, a browser or API client keeps presenting the same credentials until it is told to stop. Servers cannot revoke a credential without changing the password. These limitations are why Basic is now generally reserved for simple internal tools, machine-to-machine calls over TLS, or low-risk endpoints.

## How digest authentication works

Digest authentication was designed to avoid sending the password itself. Instead of transmitting the secret, the client sends a cryptographic *hash* derived from it, combined with values supplied by the server. The server, which also knows the password, recomputes the hash and compares.

The core idea is a challenge–response exchange. The server's `401` response includes a `WWW-Authenticate: Digest` header carrying a random value called a *nonce* (a number used once), a `realm`, and a `qop` (quality of protection) parameter. The client computes a response using a hash function — originally MD5, later strengthened options — over a formula that mixes the username, realm, password, the request method, the requested URI, the nonce, and other values. It returns these pieces, including the resulting digest, in its `Authorization` header. The server performs the same computation with its stored copy of the password and checks for a match.

Because the password never crosses the wire, digest resists casual eavesdropping even without TLS. The nonce and a client-generated `cnonce` (client nonce) plus a nonce counter are meant to prevent replay attacks, in which an attacker records a valid exchange and resends it. Including the HTTP method and URI in the hash binds the credential to a specific request, so a captured digest cannot be reused for a different one.

## Security properties and weaknesses

The two schemes trade simplicity against protection, and both have significant weaknesses that shape how they are used.

| Property | Basic | Digest |
|---|---|---|
| Password sent on the wire | Yes (Base64) | No (hashed) |
| Requires TLS for safety | Effectively yes | Recommended, but not strictly required for confidentiality |
| Replay protection | None | Yes, via nonce and counter |
| Server stores | Password (or equivalent) | Password or a derived hash |
| Modern browser support | Universal | Declining |

Digest's protection is weaker than it first appears. The original MD5-based construction is now considered cryptographically outdated, and the scheme's design has known flaws. Notably, the server must store a value from which it can verify the digest, and a malicious server can mount a *dictionary attack* — guessing common passwords and testing them against the stored data. Digest also does not protect the integrity or confidentiality of the message body, only the credential. It was never widely adopted for browsers, and support has eroded; many modern clients and servers implement it only partially or not at all.

Neither scheme provides confidentiality of the request or response content, and neither handles session management, token expiry, or fine-grained authorization. They authenticate a user for a single request; everything else is the application's responsibility.

## Role in Django REST Framework

DRF exposes both schemes as authentication classes that plug into its request pipeline. `BasicAuthentication` parses the `Authorization: Basic` header, decodes the Base64 pair, and validates the credentials against Django's user model. `SessionAuthentication` handles browser sessions, and `TokenAuthentication` and various third-party packages handle token and OAuth flows. Digest authentication is not built into DRF's core the way Basic is; where it is needed, it is typically supplied by a third-party package or an external layer such as a reverse proxy.

In DRF, authentication classes are configured per view or globally through the `DEFAULT_AUTHENTICATION_CLASSES` setting. When a request arrives, DRF tries each configured class in order until one returns a user; the resulting user and any token are attached to the request object. If no class authenticates the request and the view requires authentication, DRF returns `401` with an appropriate `WWW-Authenticate` header. A crucial DRF-specific point is that Basic authentication sends credentials on *every* request, so it must be paired with HTTPS in production; the framework documentation is explicit that Basic should be used only over TLS.

## Practical guidance and debate

The general consensus in modern API design is that Basic authentication is acceptable only over HTTPS and only for limited purposes, while digest is largely a legacy option. For user-facing applications, token-based schemes (such as DRF's `TokenAuthentication` or JSON Web Tokens) and OAuth 2.0 are preferred because they support expiry, revocation, scoping, and stateless scaling. For server-to-server calls, a long-lived token or mutual TLS is often chosen over a shared password.

There is genuine disagreement about how much protection digest still offers. Some argue it remains a reasonable fallback where TLS cannot be assumed; others hold that its reliance on outdated hashing and its poor ecosystem support make it unsuitable for new systems. What is not disputed is the central lesson both schemes teach: authentication over HTTP is only as strong as the transport beneath it, and sending or deriving credentials on every request imposes real constraints on revocation and session design. Understanding Basic and digest is therefore a foundation for reasoning about the stronger mechanisms that succeeded them.
