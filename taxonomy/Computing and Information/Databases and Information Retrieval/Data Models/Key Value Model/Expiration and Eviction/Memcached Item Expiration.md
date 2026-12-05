# Memcached Item Expiration

Memcached item expiration is the mechanism by which a key–value pair stored in a Memcached server is automatically made unavailable after a specified time, without any explicit delete request from the client. It matters because Memcached is a cache, not a database: its usefulness depends on holding data that is still valid and discarding data that is not, and expiration is the primary tool for enforcing that boundary.

## What Memcached Is and Where Expiration Fits

Memcached is an in-memory key–value store, originally written for dynamic web applications to reduce load on databases and other slower backends. A client sends simple text or binary protocol commands over a network socket to store, retrieve, and delete items. Each item is a blob of bytes (up to a configurable maximum, historically one megabyte) identified by an arbitrary string key, and each stored item carries a small amount of metadata.

That metadata includes the expiration time. Expiration is therefore not a separate subsystem bolted onto Memcached; it is a property of every item. When a client issues a `set` or `add` command, it supplies an "exptime" value. The server records the item's expiry and later refuses to return it once that moment has passed. This places Memcached expiration squarely inside the broader key–value model of expiration and eviction: expiration is time-driven and item-specific, while eviction is driven by memory pressure and applies to whichever items the server chooses.

## How Expiration Times Are Interpreted

The exptime field is a 32-bit integer, and its meaning depends on its magnitude. This dual interpretation is one of the most commonly misunderstood details of the protocol.

- If exptime is **zero**, the item never expires. It remains until it is deleted, overwritten, or evicted for lack of memory.
- If exptime is a **positive value up to a threshold of about thirty days** (expressed in seconds), it is treated as a relative offset: the item expires that many seconds after it is stored. A client setting exptime to 300 gets an item that lives roughly five minutes.
- If exptime is **larger than that threshold**, it is interpreted as an absolute Unix timestamp (seconds since 1 January 1970). A client that wants an item to expire at a specific wall-clock moment passes that moment's timestamp.

The consequence of this rule is subtle but important. Passing a large number intending "a long relative duration" silently produces an absolute time in the past, so the item is immediately expired and stores appear to fail. Clients and libraries therefore normally expose a friendlier API—such as a duration in seconds or a "never expire" sentinel—and translate it into the correct wire value, but the underlying ambiguity remains part of the protocol's design and a frequent source of bugs.

## Relative, Absolute and Never-Expiring Items

In practice, applications use three broad styles of expiration, each suited to a different caching pattern.

**Short relative TTLs** (time to live) are used for data that changes frequently or is expensive to recompute but tolerates brief staleness: rendered fragments of a web page, results of a costly query, or session lookups. A TTL of seconds to minutes bounds how long a stale value can be served.

**Absolute expiration** is used when validity is tied to a real-world deadline rather than an age—for example, a cached authentication token or a promotion that ends at a fixed moment. Here the client computes a timestamp so that every server and every client agrees on when the data becomes invalid.

**Never-expiring items** suit data that is effectively immutable for the life of the deployment: configuration blobs, reference tables, or computed values that are only replaced by an explicit write. Such items still disappear if memory fills and the server evicts them, so "never expire" means "not time-limited," not "guaranteed present."

## Lazy Expiration and Memory Reclamation

A distinctive feature of Memcached is that expiration is primarily **lazy**. The server does not run a background thread that scans the keyspace and deletes items the instant their time arrives. Instead, when a client requests a key, the server checks the item's stored expiry against the current time; if it has passed, the server treats the item as a miss, as though it were never there.

Lazy expiration is efficient because it does no work for items nobody asks about. Its cost is that expired items can continue to occupy memory until something else needs that space. Reclamation happens through two related paths:

- **Overwriting and reuse.** When a new item is stored and the server needs room, it can reclaim memory from expired items it encounters.
- **Eviction under memory pressure.** Memcached divides memory into slabs of fixed-size chunks. When a slab class is full and a new item must be stored, the server evicts items according to its eviction policy, which in modern versions is typically a least-recently-used approximation within the affected slab class. Expired items are prime candidates, but a live item can be evicted too.

A related mechanism is the **CAS** (compare-and-swap) identifier, a per-item version number. When an item is overwritten, its CAS value changes, allowing clients to detect that a value they read earlier has since been replaced. Expiration interacts with this: an expired item is logically gone, so a later store creates what is effectively a fresh item.

## Evidence, Behavior and Operational Consequences

The observable behavior of expiration is straightforward and testable: store a key with a short TTL, retrieve it before the deadline (hit), and retrieve it after (miss). What is less obvious is the set of consequences that follow from lazy reclamation and memory limits.

Because expired items may linger, the amount of memory a deployment actually has available can be lower than the sum of live items suggests. Operators therefore monitor eviction rates and item counts, since a rising eviction rate indicates the cache is too small for its working set. A cache that evicts heavily behaves unpredictably: keys vanish for reasons unrelated to their TTL, and applications must be prepared for misses at any time.

Expiration also shapes application design. Because a miss is always possible—whether from expiry, eviction, or a server restart that empties memory—correct use of Memcached treats it as an optional accelerator, never as the authoritative store. The standard pattern is *cache-aside*: the application checks the cache, and on a miss recomputes or reloads the value from the database and stores it with a TTL. Expiration then bounds staleness, while the database remains the source of truth.

## Debates, Misconceptions and Limits

Several points about Memcached expiration are genuinely contested or widely misunderstood.

The most persistent misconception is that expiration guarantees deletion at a precise moment. It does not. Expiration guarantees only that an item will not be *returned* after its time; physical removal is deferred and opportunistic. Engineers who rely on expiry for correctness—for example, to enforce a security timeout—are misusing the cache.

A second issue is the thirty-day threshold and the relative-versus-absolute ambiguity described above. It is a documented protocol rule, not a bug, but it surprises newcomers and has caused real production incidents when a large relative value was passed by mistake.

A third area is the interaction between TTL and eviction. Some practitioners argue for long or infinite TTLs and let eviction manage memory, on the theory that frequently used items will survive; others prefer short TTLs to keep data fresh. There is no universal answer, because the right choice depends on how volatile the underlying data is and how costly a stale read would be. What is clear is that TTL and eviction are different tools: TTL controls *freshness*, eviction controls *capacity*, and a well-run cache uses both deliberately rather than treating either as a substitute for the other.

Finally, Memcached's expiration model differs from that of some other key–value systems that offer active background expiry, persistence, or richer TTL semantics. Those differences reflect Memcached's original design goal—a simple, fast, volatile cache—and understanding expiration as a deliberately lightweight mechanism is the key to using it well.
