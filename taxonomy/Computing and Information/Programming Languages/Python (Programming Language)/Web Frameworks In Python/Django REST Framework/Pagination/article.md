# Pagination

Pagination is the practice of dividing a large collection of results into discrete, ordered subsets—called pages—so that a client can request and display them a manageable chunk at a time. In the context of Django REST Framework (DRF), a widely used toolkit for building web APIs in Python, pagination is a configurable feature that controls how list endpoints return data, and it matters because it bounds response size, reduces server load, and gives clients a predictable way to traverse long result sets.

## Context and purpose

An API endpoint that returns a collection—say, all users, all orders, or all log entries—can grow without limit as data accumulates. Returning every record in a single response is wasteful and often impossible: the payload may be enormous, the database query slow, and the client unable to render the result. Pagination solves this by splitting the collection into pages of bounded size and returning one page per request, along with metadata telling the client whether more pages exist and how to fetch them.

This concern is not unique to DRF or even to APIs. Pagination appears throughout computing: search engines show results in numbered pages, databases expose cursors and `LIMIT`/`OFFSET` clauses, and print documents are divided into physical pages. DRF's contribution is to standardise the pattern for RESTful web APIs built with Django, so that a developer can enable consistent paging across many endpoints with minimal code. A REST API is one that exposes resources over HTTP using standard methods such as GET, and DRF supplies the serialisation, routing, and request-handling machinery to build such APIs on top of Django's models and views.

## How pagination works in DRF

DRF implements pagination through pagination classes. A pagination class inspects the incoming request, decides how large the page should be and which slice of the queryset to return, and wraps the serialised results in a structured response. The framework ships several built-in classes, and developers can subclass them to customise behaviour.

The general flow is:

- A view that lists a collection is configured with a pagination class, either globally in settings or per view.
- When a GET request arrives, the paginator reads a page-size setting and any page-related query parameters from the URL.
- The paginator slices the underlying queryset so that only one page's worth of objects is fetched and serialised.
- The response body contains the page's items plus metadata such as the total count, links to the next and previous pages, and sometimes the current page number.

The "queryset" is Django's abstraction for a database query that has not yet been executed; slicing it translates into SQL `LIMIT` and `OFFSET` clauses, so only the requested rows are read from the database. This lazy evaluation is central to why pagination improves efficiency: the server does not load the entire table into memory.

Clients traverse the collection by following the navigation links the API returns. Because those links are absolute URLs, a client does not need to construct them itself, which keeps the client decoupled from the server's URL scheme.

## Pagination styles

DRF offers distinct pagination styles, each suited to different needs and each producing a different response shape.

**Page-number pagination** uses a `page` query parameter and a fixed page size, for example `?page=3`. The response includes the total number of records and the total number of pages, plus next and previous links. It is the most intuitive style for interfaces that show numbered pages, and it allows clients to jump directly to any page. Its weakness is that it relies on offset-based slicing: if records are inserted or deleted between requests, items can shift between pages, causing duplicates or omissions as the client pages through.

**Limit-offset pagination** is similar but expresses position with a `limit` (page size) and an `offset` (how many records to skip), for example `?limit=20&offset=40`. It offers finer control over page size per request but shares the same instability under concurrent writes and can become slow on very large tables, because the database may still have to scan the skipped rows.

**Cursor pagination** avoids offsets entirely. Instead of a numeric position, it uses an opaque cursor—typically encoding the sort key of the last item on the current page—to locate the next page. Because it seeks directly to a known position in an indexed, ordered column, it is stable under insertions and deletions and performs consistently on large datasets. The trade-off is that clients cannot jump to an arbitrary page; they can only move forward (and sometimes backward), and the collection must be ordered by a unique, unchanging field.

A rough comparison:

| Style | Position expressed as | Jump to page? | Stable under writes? |
|---|---|---|---|
| Page number | `page` | Yes | No |
| Limit-offset | `limit`, `offset` | Yes | No |
| Cursor | opaque token | No | Generally yes |

## Configuration and customisation

Pagination can be set globally through DRF's settings, so that every list view uses the same default, or applied per view by assigning a `pagination_class` attribute. Developers commonly set a default page size and allow clients to override it within limits, using a query parameter such as `?page_size=50`. Allowing unbounded client-chosen page sizes is risky, so DRF's page-size-aware classes let developers cap the maximum.

Custom pagination classes are written by subclassing a built-in class and overriding methods that determine the page size, the response structure, or the pagination style in the response body. This extensibility lets teams match their API's conventions—for example, embedding pagination metadata in a `meta` object rather than at the top level. Custom classes are also the usual route to implementing cursor pagination over a non-standard ordering or to enforce per-user page-size policies.

## Evidence and applications

Pagination is standard practice across public web APIs, and its observable effects are well documented in the performance characteristics of database queries. Offset-based queries on large tables tend to slow as the offset grows, because the database must locate and discard the skipped rows; index-based cursor queries avoid this by seeking directly. These behaviours follow from how relational databases execute `LIMIT`/`OFFSET` and indexed range scans, and they are widely reproduced in practice.

Typical applications include:

- Mobile and single-page applications that load a feed incrementally as the user scrolls.
- Data-export and reporting tools that process a large table in batches.
- Public APIs that must protect themselves from clients requesting entire tables at once.

Pagination also interacts with other API concerns. It affects caching, because different pages are different URLs; it affects rate limiting, because a client paging through many pages makes many requests; and it affects client code, which must handle the "no next page" case cleanly.

## Debates and limitations

Practitioners disagree about defaults and about which style to prefer. Page-number pagination is friendlier for human-facing interfaces, while cursor pagination is generally recommended for large or frequently changing datasets; the right choice depends on the access pattern rather than being universally correct. There is also genuine tension between stability and navigability: cursor pagination is stable but cannot jump to an arbitrary page, whereas page-number pagination is navigable but can skip or repeat records when the underlying data changes between requests.

A common misunderstanding is that pagination reduces the total work of reading a collection. It reduces the work per request and the memory and bandwidth per response, but a client that walks every page still issues many queries and transfers the whole dataset over time. Pagination manages resource use and latency; it does not eliminate the cost of the data itself. Another subtlety is that pagination metadata such as a total count can be expensive to compute on large tables, which is one reason cursor pagination often omits it.

Finally, the correctness of pagination depends on a stable sort order. If the ordering is not unique, records with equal sort values may appear on multiple pages or be missed, so a unique tiebreaker field is usually required. This is a frequent source of subtle bugs in APIs that paginate over non-unique columns.
