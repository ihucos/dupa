# Core API and Schema Introspection

Core API and schema introspection in Django REST Framework (DRF) refers to the machinery that lets a web API describe itself: the Core API specification that defines a machine-readable format for an API's structure, and the schema introspection tools that generate such descriptions from DRF views, serializers, and URL configurations. This matters because a self-describing API can be consumed by client generators, documentation renderers, and interactive tools without hand-written documentation that drifts out of sync with the code.

## What the Core API Is

The "Core API" is a specification for describing the structure of a web API in a way that is independent of any particular programming language. It models an API as a set of *links*, each with a URL, a name, an optional description, and a set of fields describing the data the link accepts or returns. Fields carry a type (such as string, integer, or nested object), whether they are required, and whether they are read-only.

The central idea is that a client should be able to discover what an API can do at runtime rather than relying on out-of-band documentation. A Core API document is itself a structured object, so a generic client can read it and present available endpoints, form fields, and constraints to a user or to another program. DRF implements this model through its `coreapi` package, which provides a `Document` object, a `Link` type, and `Field` types representing the parameters of each endpoint.

A related but distinct concept is the *schema*, which is a description of the same information expressed in a standard format such as OpenAPI (formerly Swagger) or JSON Schema. Where Core API was DRF's own abstraction, schema generation produces documents in widely adopted formats. The two ideas overlap heavily: both answer the question "what does this API expose, and what does each endpoint expect?"

## Why Self-Describing APIs Matter

Hand-written API documentation is fragile. When a serializer gains a field or a view changes its allowed methods, prose documentation silently becomes wrong. Introspection solves this by deriving the description from the same code that handles requests, so the description and the behaviour share a single source of truth.

The practical consequences are significant. Interactive documentation tools can render a browsable page where developers try requests directly. Client libraries can be generated for many languages from one schema. Automated tests can verify that the API matches its declared contract. API gateways and validation proxies can enforce the schema on incoming traffic. In each case the value comes from the description being accurate, which is exactly what introspection is meant to guarantee.

## How Introspection Works

DRF's schema generation follows a pipeline. First, a `SchemaGenerator` is instantiated, typically with a title and other metadata. It is then asked to produce a schema for a set of URL patterns, usually the project's root URL configuration. The generator walks the URL tree, and for each view it encounters it asks the view for a schema representation.

The mechanism relies on DRF's `APIView` and its subclasses implementing the `schema` attribute, which returns a `Schema` object (or a `AutoSchema` instance in later versions). The `AutoSchema` class inspects the view's attributes: the serializer classes assigned to `serializer_class` or returned by `get_serializer`, the HTTP methods the view supports, and the queryset used for filtering. From these it derives the fields, their types, and the request and response bodies.

Serializers are the richest source of information. A `Serializer` or `ModelSerializer` declares fields with types and options such as `required`, `read_only`, and `help_text`. The introspection layer maps each serializer field to a schema field type. For example, a `CharField` becomes a string, an `IntegerField` becomes an integer, and a nested serializer becomes a nested object. Because `ModelSerializer` can infer fields automatically from a Django model, this mapping can propagate model-level constraints into the API description.

The `coreapi` package complements this by providing a `Schema` class that renders the introspected structure into a `Document`. The `SchemaGenerator.get_schema()` method returns a `Document`, which can be serialised to JSON or another format. A `CoreAPI` client can then load that document and expose the described links as callable objects.

## Key Types and Components

Several components form the introspection stack:

- **`SchemaGenerator`** — the entry point that walks URL patterns and produces a schema document.
- **`AutoSchema`** — the default per-view introspector that derives fields and operations from serializers and view metadata.
- **`Schema`** — a base class that presents the introspected structure; subclasses adapt it to a particular output format.
- **`Field`** — represents a single parameter or response field, with a type, required flag, and optional description.
- **`Link`** — represents a callable endpoint, combining a URL, an HTTP method, and the fields it accepts.
- **`Document`** — the top-level container holding links and metadata, which is what clients consume.

A concrete example helps. A viewset for a `Book` model with a `BookSerializer` exposing `title` (string, required) and `author` (string, required) will, when introspected, produce a link for the collection endpoint that accepts a body containing those two fields, and a link for the detail endpoint that accepts an identifier and returns the same fields. The generator does not need to be told this explicitly; it reads the serializer.

## Applications and Uses

The most visible application is interactive documentation. Tools built on Core API or OpenAPI render a page listing endpoints, showing request and response shapes, and often allowing live requests. DRF's own browsable API and third-party documentation packages use schema information to build these pages.

A second application is client generation. Given a schema, a generator can emit a typed client library in Python, JavaScript, or another language, sparing developers from writing request code by hand. Because the schema is derived from the server, the client stays aligned with the server as it evolves.

A third application is validation and testing. A schema can be used to validate that a deployed API still conforms to its contract, catching accidental breaking changes. Contract tests can assert that the schema matches expectations, and CI pipelines can fail when a change alters the public interface unexpectedly.

## Limitations and Debate

Introspection is only as good as the code it reads. When a view's behaviour depends on runtime logic that the introspector cannot see — for example, a serializer chosen conditionally inside `get_serializer_class`, or a response shape that varies by user role — the generated schema may be incomplete or misleading. Developers can override `AutoSchema` methods to supply the missing information, but this reintroduces manual effort and the risk of drift.

There is also genuine disagreement about which format to target. Core API was DRF's original approach, but the wider ecosystem converged on OpenAPI, and DRF's schema generation was reworked to support OpenAPI as the primary output, with Core API support deprecated in later versions. This reflects a broader tension between a framework-specific abstraction and a community standard. The practical guidance is to treat the schema as a first-class artefact: generate it, review it, and keep it honest, rather than assuming introspection is automatic and always correct.
