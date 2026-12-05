# Method Not Allowed Response

A Method Not Allowed response is the HTTP reply a server sends when a client requests a valid resource using a request method the resource does not support, identified by the status code 405. In the Django REST Framework (DRF), this response is produced automatically by the `APIView` class when a request reaches a view that has no handler for the incoming HTTP method, making it a central mechanism for enforcing which operations an endpoint permits.

## What the Response Is

HTTP defines a small set of request methods, each expressing an intent: `GET` retrieves a representation, `POST` submits data to create or process something, `PUT` replaces a resource, `PATCH` partially modifies it, `DELETE` removes it, and `HEAD` and `OPTIONS` retrieve metadata. A given resource need not support every method. When a client uses a method the server recognizes as valid in general but not permitted for that particular resource, the correct reply is status 405.

The 405 status is distinct from its neighbours. A 404 Not Found means the resource itself is unknown. A 501 Not Implemented means the server does not recognize or support the method at all, anywhere. A 405 sits between them: the resource exists, the method is understood, but the combination is not allowed. This distinction matters because it tells a client that the URL is correct and that a different method might succeed, which is actionable information.

A well-formed 405 response should include an `Allow` header listing the methods the resource does support. This lets a client discover the correct approach without guessing, and it is part of the HTTP specification's expectations for the status.

## Where It Arises in Django REST Framework

DRF is a toolkit for building web APIs on top of Django. Its `APIView` class is the base class for class-based views that handle HTTP requests. Subclasses define methods named after the HTTP verbs they support — `get`, `post`, `put`, `patch`, `delete`, and so on — each receiving the request and returning a response.

When a request arrives, DRF's dispatch machinery inspects the method name, lowercases it, and looks for a matching handler method on the view instance. If a handler exists, it is called. If no handler exists, the view does not silently fail or return a generic server error; it constructs and returns a 405 response. This is the "method not allowed" path.

The behaviour is deliberate design. It means a developer declares supported operations simply by writing the corresponding methods and omitting the rest. A read-only endpoint that defines only `get` will automatically reject `POST`, `PUT`, and `DELETE` with 405, without any explicit guard code. The framework turns the absence of a method into an enforced policy.

## How the Mechanism Works

The relevant logic lives in the view's dispatch method, inherited from Django's `View` base class and adapted by DRF. The sequence is roughly as follows.

First, the view checks whether the incoming method name corresponds to an attribute on the instance. Method names are normalized to lowercase, so an incoming `GET` looks for a `get` attribute. If found and callable, it is invoked with the request.

If no such attribute exists, the view builds an error response. DRF routes this through its exception-handling layer: it raises or constructs a `MethodNotAllowed` exception, which the framework converts into an HTTP response with status 405. The response body is typically a JSON object describing the error, consistent with DRF's default error format, though this depends on the configured renderer and exception handler.

Crucially, the `Allow` header is populated from the set of handler methods the view actually defines. DRF inspects which of the standard method names are present on the class and lists the corresponding uppercase HTTP verbs. A view defining `get` and `post` will therefore advertise `Allow: GET, POST`, and a client attempting `DELETE` receives a 405 carrying that header.

The check happens before any permission or authentication logic specific to the missing method, because there is no method to run. However, authentication and permission checks that apply at the view level may still execute depending on configuration, which can affect whether an unauthorized client sees a 405 or a 401 or 403 instead. This ordering is a subtle but important detail: the method check and the permission check interact, and the observable status can depend on which runs first.

## Types and Related Cases

The 405 response appears in several related forms within DRF.

- **Explicit method omission.** A view defines only some verbs; others yield 405. This is the most common case.
- **ViewSets and routers.** When DRF's `ViewSet` classes are mapped to URLs by a router, the router generates a view whose allowed methods depend on the actions defined. Requesting an unmapped method produces 405, sometimes via the generated routing layer rather than a hand-written view.
- **Generic views.** DRF's generic views (for example, list and detail views) mix in specific method handlers. A detail view without a delete mixin will reject `DELETE` with 405.
- **`OPTIONS` and `HEAD`.** These are often handled specially. `OPTIONS` frequently returns metadata about the resource, and `HEAD` may be derived from `GET`. Their treatment can differ from other methods and is a frequent source of confusion.

A closely related but distinct response is 403 Forbidden, returned when the method is allowed but the client lacks permission. The distinction — method not allowed versus method allowed but denied — is meaningful and should be preserved by API designers.

## Evidence, Applications and Client Behaviour

The 405 response is observable through any HTTP client. Sending a `DELETE` to a read-only endpoint and inspecting the status line and `Allow` header demonstrates the mechanism directly. Automated API tests frequently assert on these responses to confirm that an endpoint exposes exactly the intended surface, making 405 a tool for contract testing as well as runtime enforcement.

For clients, a 405 is a signal to reconsider the request. A well-behaved client can read the `Allow` header and adjust. API documentation tools and interactive consoles often use `OPTIONS` responses, related to the same metadata, to describe available methods.

The response also has security-adjacent value. By rejecting unsupported methods uniformly, an API avoids accidentally exposing destructive operations. If a developer forgets to define a `delete` handler, the framework's default is refusal rather than silent success, which is the safer failure mode.

## Debates, Limitations and Common Misunderstandings

Several points are contested or frequently misunderstood.

The most common confusion is between 405 and 404. Some APIs deliberately return 404 for disallowed methods on sensitive resources to avoid revealing that a resource exists — a practice sometimes called "security through obscurity." This conflicts with the HTTP specification's guidance to use 405 with an `Allow` header, and the choice is a genuine trade-off between discoverability and information disclosure. Reasonable practitioners disagree.

Another ambiguity concerns the interaction between method checking and permission checking. Whether a client sees 405 or 403 can depend on the order in which DRF evaluates these, and this ordering has changed across framework versions and can be customized. Developers relying on a specific status should verify it rather than assume.

The `Allow` header itself is sometimes omitted or incomplete, particularly when custom exception handlers or middleware intercept the response. A 405 without `Allow` is less useful to clients, though still technically a valid signal that the method is wrong.

Finally, there is the question of `OPTIONS` and `HEAD`. Because these are often auto-generated, a view may appear to "allow" them even when the developer never wrote handlers. This can surprise developers inspecting the allowed-method set, and it means the effective method surface of a DRF view is not always identical to the set of methods written by hand.

Despite these wrinkles, the 405 response in DRF is a stable, well-established behaviour. It reflects a general principle in API design: a resource should advertise what can be done to it, and refuse clearly and consistently when asked to do something it does not support.
