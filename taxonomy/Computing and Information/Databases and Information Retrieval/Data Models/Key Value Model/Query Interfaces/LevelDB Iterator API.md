# LevelDB Iterator API

The LevelDB Iterator API is the ordered, bidirectional cursor interface that LevelDB exposes for reading the key-value pairs stored in a database, and it is the primary mechanism through which applications scan ranges of keys rather than fetching them one at a time. Because LevelDB is an embedded key-value store organized as a sorted log-structured merge tree, the iterator is not merely a convenience but the natural way to traverse data in key order.

## Context

LevelDB is a library, not a server: it is linked into an application and reads and writes its own on-disk files directly. Its data model is a single flat keyspace mapping byte-string keys to byte-string values, sorted lexicographically by the internal comparator (by default, bytewise comparison). Point lookups (`Get`) retrieve one value by exact key, but many workloads—range scans, prefix scans, ordered traversal, pagination—need to visit many keys in sorted order. The iterator API exists to serve those workloads. It sits alongside `Get`, `Put`, `Delete`, `WriteBatch`, and snapshots as one of the core query interfaces of the key-value model.

## How it works

An iterator is obtained from a database handle, typically via `NewIterator` with a read option specifying whether to read from a snapshot. The returned object behaves like a cursor with a small set of methods:

- `SeekToFirst` and `SeekToLast` position the cursor at the smallest and largest keys.
- `Seek(target)` positions at the first key greater than or equal to `target`, enabling range scans.
- `Next` and `Prev` move forward and backward one entry.
- `Valid` reports whether the cursor currently points at an entry.
- `key` and `value` return the current key and value.
- `status` reports any error encountered during traversal.

The canonical range-scan pattern is to `Seek` to the lower bound and then call `Next` while `Valid` is true, stopping when the key exceeds the upper bound. Because keys are sorted, a scan over a contiguous prefix is efficient: keys sharing a prefix are physically adjacent in the ordering.

Internally, an iterator merges results from several sources—the in-memory memtable, immutable memtables awaiting flush, and the sorted-string tables (SSTables) on disk. A merging iterator combines these streams into one logically ordered sequence, and a filtering layer removes keys that have been deleted or superseded by a newer version. This design is why iterators reflect a consistent, ordered view even though data is spread across memory and multiple files.

## Consistency and snapshots

A recurring subtlety is what an iterator observes when the database is modified during traversal. By default an iterator can see concurrent writes, which makes its view potentially inconsistent. To obtain a stable view, the application creates a snapshot and passes it in the read options; the iterator then sees the database exactly as of that snapshot, ignoring later writes. This is the standard way to perform a consistent scan while other threads continue to write. Iterators and snapshots must be released explicitly, since they pin resources such as memtables and file versions.

## Significance and debates

The iterator API matters because it turns a simple key-value store into a usable ordered index. Systems built on LevelDB—and on engines that inherit its design, such as RocksDB—use range scans for secondary indexes, time-series queries, pagination, and ordered iteration over user data. The interface also influenced later embedded stores, which often expose nearly identical cursor semantics.

Two points are commonly debated or misunderstood. First, iterator performance is not uniform: a scan that touches many SSTables may do substantial merging and decompression work, and reverse iteration is often slower than forward iteration because of how on-disk blocks are laid out. Second, the API is intentionally minimal and unsafe by modern standards—there is no automatic bounds checking, and failing to release iterators or snapshots can retain memory and files. Whether this low-level, explicit style is a strength (predictable, zero-overhead) or a liability (error-prone) is a matter of design philosophy rather than settled fact, and different embedded databases have answered it differently.
