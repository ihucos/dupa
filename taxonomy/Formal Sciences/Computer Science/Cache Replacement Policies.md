# Cache Replacement Policies

Cache replacement policies are algorithms used by a cache to decide which stored item to evict when new data must be inserted but the cache is full. They are a central concern in computer architecture, operating systems, databases, and distributed systems, wherever a small fast memory holds a subset of a larger slow memory. The goal is generally to maximize the hit rate—the fraction of requests served from the cache—under constraints of limited capacity, cost, and access latency.

## The Eviction Problem

A cache maps a large address or key space onto a small number of slots. When a request misses, the cache must fetch the data and choose a victim among existing entries. The optimal offline policy is Belady's algorithm (MIN), which evicts the item whose next use is farthest in the future. Because future accesses are unknown in practice, real policies rely on past behavior as a heuristic, and no online policy can match the optimal one in general.

## Classical Policies

**Least Recently Used (LRU)** evicts the item that has gone unused for the longest time, based on temporal locality: recently used items are assumed likely to be reused. LRU is simple to reason about and performs well on many workloads, but maintaining exact recency order requires a list or timestamp per entry, which is costly for large or highly associative caches.

**First-In, First-Out (FIFO)** evicts the oldest inserted item regardless of use. It is cheap to implement but can evict frequently reused data, a weakness known as Belady's anomaly, where adding cache capacity can paradoxically increase misses.

**Least Frequently Used (LFU)** evicts the item with the fewest accesses. It favors consistently popular entries but suffers from cache pollution by stale items that accumulated counts long ago, and it needs counters that must eventually be aged or decayed.

**Random replacement** evicts an arbitrary entry. It is trivial to implement in hardware, avoids pathological patterns, and often performs surprisingly close to LRU on real workloads.

## Approximations and Hybrids

Exact LRU is often too expensive, so hardware caches use approximations. The **clock** algorithm arranges entries in a circular buffer with a reference bit; a sweeping hand clears set bits and evicts the first unset entry, approximating LRU at low cost. Variants such as second-chance and CLOCK-Pro refine this behavior.

Hybrid policies combine signals. **Segmented LRU (SLRU)** divides the cache into probationary and protected segments, promoting items on reuse. **ARC** (Adaptive Replacement Cache) dynamically balances recency and frequency by maintaining ghost lists of recently evicted keys and tuning the split between them. **LIRS** targets workloads with weak recency but strong inter-reference reuse. **2Q** similarly separates recent and frequent data.

## Scan Resistance and Modern Policies

Sequential or streaming accesses can flush a recency-based cache, a problem called scan pollution. Policies such as **LRU-K**, which tracks the time of the K-th most recent access, and **LIRS** are designed to resist this. In storage and content delivery, **TinyLFU** and its descendant **W-TinyLFU** use a compact frequency sketch as an admission filter, admitting a new item only if it is likely to be reused more than the candidate victim. This approach has been widely adopted in key-value stores and web caches.

## Practical Considerations

Real systems often mix policies. Multi-level caches may use different rules per level; set-associative caches apply the policy per set; and replacement interacts with write policies, prefetching, and coherence protocols. Workload characteristics—locality, working-set size, and access skew—determine which policy wins, and production systems frequently tune or learn replacement behavior adaptively rather than committing to a single fixed rule.
