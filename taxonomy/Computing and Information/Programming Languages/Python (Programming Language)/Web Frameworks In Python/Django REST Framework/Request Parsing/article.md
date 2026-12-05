# Request Parsing

Request parsing is the process by which a web framework reads an incoming HTTP request and converts its raw bytes — the request line, headers, URL query string, and body — into structured data that application code can use. In Django REST Framework (DRF), request parsing is the layer that turns a stream of bytes from a client into a Python object such as a dictionary, a query set of filters, or an uploaded file, and it is the first step in nearly every API interaction.

## Context and background

HTTP is a text-based protocol. A client sends a request consisting of a method (GET, POST, PUT, PATCH, DELETE), a path, a set of headers, and optionally a body. The body may be encoded in any of several formats: form-encoded key–value pairs, JSON, XML, multipart form data (used for file uploads), or something custom. The server receives these bytes over a socket and must decide how to interpret them.

Django, the web framework DRF extends, already performs a basic form of parsing. It exposes `request.GET` for query parameters and `request.POST` for form-encoded bodies, and it handles multipart uploads through its file handling machinery. This works well for HTML form submissions, which is what Django was originally designed around. It is less convenient for APIs, where clients commonly send JSON, expect content negotiation (the ability to request a response format), and need consistent handling of structured errors.

DRF was created to fill that gap. Its central abstraction is the `Request` object, which wraps Django's underlying `HttpRequest` and defers body parsing until the parsed data is actually needed. This lazy approach avoids parsing work when a view never touches the body, and it lets DRF choose a parser based on the request's declared content type.

## How parsing works

When a request reaches a DRF view, DRF wraps the raw Django request in a `Request` instance. The `Request` object stores a reference to the original request and a list of parser classes. When application code accesses `request.data`, DRF iterates over the configured parsers, asking each whether it can handle the incoming content type. The first parser that claims the request parses the body and returns the resulting Python object; that result is cached so subsequent accesses do not re-parse.

Two properties matter most:

- `request.data` returns the parsed body. For JSON, this is typically a dictionary or list. For form data, it is a `QueryDict` (a dictionary-like structure that can hold multiple values per key). For multipart requests, it includes uploaded files.
- `request.query_params` returns the parsed URL query string, analogous to Django's `request.GET` but named to reflect that it applies to all HTTP methods, not just GET.

The parser selection is driven by the `Content-Type` header. A request with `Content-Type: application/json` is routed to the JSON parser; `application/x-www-form-urlencoded` goes to the form parser; `multipart/form-data` goes to the multipart parser. If no parser can handle the content type, DRF raises an `UnsupportedMediaType` error, which surfaces as an HTTP 415 response. If the body is malformed — for example, invalid JSON — DRF raises a `ParseError`, which surfaces as HTTP 400.

## Parser classes and configuration

DRF ships with a small set of built-in parsers, each handling one family of content types:

| Parser | Handles | Typical use |
|---|---|---|
| `JSONParser` | `application/json` | Modern API clients, JavaScript front ends |
| `FormParser` | `application/x-www-form-urlencoded` | HTML forms, simple clients |
| `MultiPartParser` | `multipart/form-data` | File uploads, forms with files |
| `FileUploadParser` | Raw file bodies | Single-file upload endpoints |

Parsers can be configured globally through the `DEFAULT_PARSER_CLASSES` setting, per view using the `parser_classes` attribute, or per viewset. This flexibility matters because different endpoints have different needs. An endpoint that accepts only JSON can be restricted to `JSONParser`, which rejects form submissions and reduces the attack surface. An upload endpoint can add `MultiPartParser`. A public endpoint might accept both JSON and form data for compatibility with older clients.

Because DRF parses lazily, the parser list is consulted only when `request.data` is accessed. A view that reads only `request.query_params` never triggers body parsing, which is a small but real efficiency gain and avoids errors on requests whose bodies are irrelevant.

## Structured validation versus parsing

Parsing and validation are distinct steps that are often confused. Parsing answers the question "what did the client send?" and produces a Python object. Validation answers "is this object acceptable?" and is handled by serializers, not parsers. A parser will happily produce a dictionary containing unexpected keys, wrong data types, or missing fields; it is the serializer that enforces the schema.

This separation is deliberate. Parsing is generic and content-type-driven, while validation is domain-specific and defined by the application. For example, a JSON body `{"age": "not a number"}` parses successfully into a dictionary but fails serializer validation when the field is declared as an integer. Keeping the two concerns apart means parsers can be reused across many endpoints with different schemas, and error messages can distinguish "I could not read your request" (a parse error, HTTP 400 with a parsing message) from "I read it but it is invalid" (a validation error, HTTP 400 with field-level details).

## Applications and practical consequences

Request parsing underlies every DRF feature that consumes client input. Filtering backends read `request.query_params` to build database queries. Authentication classes read headers to identify the user. Pagination reads query parameters for page and page size. Throttling reads the client's identity, often derived from headers or the request body. File upload endpoints depend on the multipart parser to separate form fields from binary file parts.

The choice of parser also has security implications. Accepting multipart data on an endpoint that does not need it widens the range of inputs the server must handle. JSON parsers must guard against deeply nested or excessively large payloads, which can consume memory or CPU; frameworks and deployment configurations typically impose body size limits. The `Content-Type` header is client-supplied and therefore untrusted, so parsers must handle malformed or misleading values without crashing.

In practice, most DRF developers interact with parsing indirectly. They write a view, access `request.data`, and pass it to a serializer. The framework's defaults — JSON, form, and multipart parsers enabled globally — cover the common cases, and customization is needed mainly for unusual content types, strict input policies, or upload-heavy endpoints.

## Debates and limitations

There is no universal agreement on how much parsing a framework should do automatically. DRF's lazy, content-type-driven model is convenient but can surprise developers who expect `request.data` to be available immediately or who forget that parsing errors surface only on first access. Some frameworks parse eagerly and expose the result as a plain attribute; others, particularly in typed languages, generate parsing code from schema definitions. Each approach trades explicitness against convenience.

A recurring source of confusion is the difference between `request.data` and Django's `request.POST`. They overlap for form-encoded requests but diverge for JSON, where `request.POST` is empty and `request.data` holds the parsed payload. Developers migrating from plain Django to DRF often encounter this. Similarly, `request.query_params` and `request.GET` are functionally equivalent, and the renaming is a naming convention rather than a behavioral change.

Finally, parsing is only as reliable as the content type declaration. A client that sends JSON without setting `Content-Type: application/json` may have its body routed to the wrong parser or rejected outright. This is a protocol-level ambiguity rather than a framework defect, but it explains many "my API returns 415" reports. The practical remedy is to ensure clients set the header correctly and to configure parsers that match the formats the API actually intends to accept.
