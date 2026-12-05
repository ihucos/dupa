# Using Headers to Diagnose 405 Errors

A 405 Method Not Allowed response is an HTTP status code returned when a server recognises a request's URL but does not support the HTTP method used to reach it. Using headers to diagnose 405 errors means reading the response headers — and, where available, the request headers — to determine why a specific method was rejected and what methods the endpoint actually accepts.

This is a practical diagnostic skill rather than a theoretical one. Because a 405 is often indistinguishable from a 404 at the level of the user's intent ("it didn't work"), the headers are frequently the only reliable evidence about which layer of the stack rejected the request and what the correct call should have been.

## What a 405 Response Actually Means

HTTP defines a set of request methods — GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS, and others — that express the client's intent for a resource identified by a URL. A 405 response says the resource exists and is addressable, but the server will not process *this* method against it. This distinguishes 405 from 404 Not Found (no matching resource) and from 501 Not Implemented (the server does not recognise the method at all, regardless of resource).

The distinction matters because it points to different fixes. A 404 suggests a wrong URL, a routing mistake, or a missing object. A 405 suggests the URL is right but the verb is wrong, or the server's routing configuration has not exposed that verb for that path.

In practice, 405s arise in several common situations:

- A client sends POST to an endpoint that only accepts GET, or vice versa.
- A URL matches a route, but the framework's method dispatch table has no handler for the incoming verb.
- A reverse proxy, load balancer, or middleware rejects a method before the application sees it.
- A client library defaults to a method the developer did not intend, such as sending GET when the API expects POST.

## The Headers That Carry the Diagnostic Signal

The most important header in a 405 response is `Allow`. RFC 9110, the current core HTTP specification, requires that a 405 response include an `Allow` header listing the methods the target resource supports. For example:

```
HTTP/1.1 405 Method Not Allowed
Allow: GET, HEAD, OPTIONS
Content-Type: application/json
```

Reading `Allow` immediately answers the central diagnostic question: what should the client have sent? If the client sent POST and the server replies `Allow: GET, OPTIONS`, the mismatch is unambiguous.

Several other headers matter for diagnosis:

- **`Content-Type`** on the response tells you what format the error body is in — JSON, HTML, or plain text — which often reveals *which* layer produced the response. A framework-generated JSON error looks different from a proxy's HTML error page.
- **`Server`** and **`Via`** identify the software that generated the response. If `Server` names a proxy or CDN rather than the application server, the rejection may have happened before reaching the application.
- **`Access-Control-Allow-Methods`** appears in responses to CORS preflight requests (OPTIONS). A browser may report a 405-like failure when the preflight response does not list the method the actual request will use. This is a frequent source of confusion because the error the developer sees in the browser console is a CORS error, while the underlying cause is a method not permitted.
- **`X-...` custom headers** and framework-specific headers such as Django's `X-Frame-Options` or DRF's error metadata can help identify the producing component.

On the request side, the headers a client sent are equally diagnostic. `Content-Type`, `Content-Length`, and `Authorization` can explain why a server rejected a method — for instance, a POST rejected because it lacked a required content type, or a method rejected by authentication middleware before dispatch.

## Why the Allow Header Is Not Always Enough

The `Allow` header is required by specification, but real deployments are messier. Some frameworks omit it or populate it incompletely. Some proxies strip it. Some applications return a generic error body with no `Allow` at all, particularly when a custom exception handler intercepts the response.

When `Allow` is missing or untrustworthy, diagnosis falls back to inference:

- Compare the response's `Content-Type` and `Server` headers against known signatures of each layer in the stack.
- Send an `OPTIONS` request to the same URL. Many frameworks respond to OPTIONS with an `Allow` header even when they do not for other methods, because OPTIONS is defined to describe the resource's communication options.
- Send a `HEAD` request, which is semantically identical to GET without a body, to test whether GET is supported.
- Inspect the error body. Framework defaults often name the view or route that rejected the request.

These techniques are heuristics, not guarantees. A proxy that returns 405 for a method it does not forward may still answer OPTIONS with its own `Allow` list, which describes the proxy's policy rather than the application's.

## A Concrete Diagnostic Workflow

A disciplined sequence reduces guesswork:

1. **Capture the full response.** Record the status line, all response headers, and the body. Tools such as `curl -i` or `curl -v` show headers directly; browser developer tools show them under the Network tab.
2. **Read `Allow` if present.** This is the single highest-value header. Note every method listed.
3. **Compare against the method sent.** If the sent method is absent from `Allow`, the fix is usually to change the client's method or to add a handler for that method on the server.
4. **Check `Content-Type` and `Server`.** Determine whether the response came from the application framework, a web server, a proxy, or a CDN. This locates the rejecting layer.
5. **If CORS is involved, inspect the preflight.** Look at the OPTIONS response's `Access-Control-Allow-Methods` and `Access-Control-Allow-Headers`. A method absent there will be blocked by the browser even if the server would accept it.
6. **Reproduce minimally.** Send the same request with `curl` to eliminate client-library behaviour as a variable.

This workflow is deliberately ordered from most to least specific evidence. The `Allow` header is authoritative when present; the remaining headers narrow down the source when it is not.

## Headers in Django REST Framework Contexts

In Django REST Framework (DRF), a 405 typically originates from the `APIView` dispatch mechanism. Each view class defines handler methods named after lowercase HTTP verbs — `get`, `post`, `put`, `patch`, `delete`. When a request arrives, the dispatcher looks up a handler matching the incoming method. If none exists, DRF raises `MethodNotAllowed`, which produces a 405 response.

DRF's default behaviour includes an `Allow` header derived from the handler methods the view defines. This makes DRF endpoints comparatively easy to diagnose: the `Allow` header directly reflects the view's implemented verbs. If a view defines only `get` and `post`, a PUT request yields a 405 with `Allow: GET, POST, OPTIONS` (OPTIONS is added automatically unless disabled).

Two complications are worth noting. First, DRF's browsable API renders an HTML error page by default, so `Content-Type` may be `text/html` rather than `application/json` unless the client sends an `Accept: application/json` header. This means the *request* header `Accept` influences the *response* format, and a developer reading a rendered HTML page may miss the machine-readable detail. Second, custom exception handlers or middleware can override the default response and drop the `Allow` header, in which case the framework's own behaviour no longer explains what the client sees.

## Interpretation, Limits, and Common Misreadings

Headers are strong evidence but not self-interpreting. Several misreadings recur:

- **Treating 405 as 404.** Because many clients surface both as generic failures, developers sometimes assume a URL is wrong when the URL is correct and only the method is wrong. The `Allow` header resolves this immediately when present.
- **Assuming the application produced the response.** A `Server` header naming a proxy indicates the request may never have reached the application. In that case, changing application code will not help.
- **Confusing CORS failures with 405s.** A browser may block a request because the preflight response did not permit the method. The underlying server may actually support the method; the problem is the CORS policy, not the routing.
- **Over-trusting a missing `Allow`.** Its absence does not prove the method is unsupported; it may indicate a non-compliant or intercepting layer.

There is genuine variation across frameworks and deployments in how faithfully `Allow` is populated, and the specification's requirement is not universally honoured in practice. The headers remain the best available evidence, but they should be read alongside the error body, the request's own headers, and a minimal reproduction.

## Why This Matters

Method mismatches are among the most common integration failures in web APIs, and they are also among the easiest to fix once correctly identified. Headers convert an opaque failure into a specific, actionable diagnosis: which methods are permitted, which layer rejected the request, and whether the cause lies in the client, the application, or the infrastructure in between. For anyone building or consuming HTTP APIs, reading the `Allow` header first — and the surrounding headers when it is absent — is a small habit that resolves a large class of otherwise confusing errors.
