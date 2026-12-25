#!/usr/bin/env python3
"""Seed the system design reference library.

Idempotent: components are upserted by slug and their sections, diagrams and
attributes are replaced so edits here always win.

Usage (inside the api container):
    python seed_system_design.py
"""
import html
import sys

from app import create_app, db
from app.models import (
    SystemDesignAttribute,
    SystemDesignCategory,
    SystemDesignComponent,
    SystemDesignDiagram,
    SystemDesignSection,
)


# ---------------------------------------------------------------------------
# Diagram helpers (markup uses the .dg-* classes in index.css)
# ---------------------------------------------------------------------------

def _canvas(inner: str) -> str:
    return f'<div class="dg-canvas">{inner}</div>'


def _note(text: str) -> str:
    return f'<div class="dg-note">{text}</div>'


def _box(label: str, sub: str = "") -> str:
    sub_html = f'<span class="dg-box-sub">{html.escape(sub)}</span>' if sub else ""
    return f'<div class="dg-box"><span class="dg-box-label">{html.escape(label)}</span>{sub_html}</div>'


def _flow(items, note: str | None = None) -> str:
    parts = []
    for index, item in enumerate(items):
        label, sub = item if isinstance(item, tuple) else (item, "")
        parts.append(_box(label, sub))
        if index != len(items) - 1:
            parts.append('<span class="dg-arrow-inline">→</span>')
    body = f'<div class="dg-flow">{"".join(parts)}</div>'
    return body + (_note(note) if note else "")


def _stack(items, note: str | None = None) -> str:
    parts = []
    for index, item in enumerate(items):
        label, sub = item if isinstance(item, tuple) else (item, "")
        parts.append(_box(label, sub))
        if index != len(items) - 1:
            parts.append('<div class="dg-arrow">↓</div>')
    body = f'<div class="dg-stack">{"".join(parts)}</div>'
    return body + (_note(note) if note else "")


def _ascii(art: str, note: str | None = None) -> str:
    body = f'<pre class="dg-ascii">{html.escape(art.strip(chr(10)))}</pre>'
    return body + (_note(note) if note else "")


# ---------------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------------

CATEGORIES = [
    {
        "slug": "core-building-blocks",
        "title": "Core Building Blocks",
        "description": "The pieces almost every large system is assembled from: traffic distribution, caching, delivery and storage edges.",
        "sort_order": 1,
    },
    {
        "slug": "data-and-storage",
        "title": "Data & Storage",
        "description": "How data is stored, split and copied: databases, key-value stores, sharding, replication and consistent hashing.",
        "sort_order": 2,
    },
    {
        "slug": "reliability-and-coordination",
        "title": "Reliability & Coordination",
        "description": "Keeping systems correct under load and failure: rate limiting, circuit breaking, idempotency and distributed transactions.",
        "sort_order": 3,
    },
]

COMPONENTS = [
    # ------------------------------------------------------------------ core
    {
        "category": "core-building-blocks",
        "slug": "load-balancer",
        "name": "Load Balancer",
        "tagline": "Distributes requests across a pool of servers so you can scale horizontally and survive individual failures.",
        "summary": "Sits between clients and backends, choosing a target per request and removing unhealthy ones from rotation.",
        "sections": [
            ("What it is", "A load balancer sits between clients and a set of backends and picks a backend for each request. **L4** balances TCP/UDP flows using IP and port only; **L7** understands HTTP, so it can route by path, host or header, terminate TLS, retry failed requests and inject headers.", "default"),
            ("How it works", "Common policies: round robin, least connections, weighted, IP hash, and consistent hashing when backends hold cache state. Health checks (active probes or passive error tracking) pull unhealthy targets out of rotation; connection draining lets in-flight requests finish during a deploy.", "default"),
            ("Failure behaviour", "The balancer must not be a single point of failure: run an active/passive pair with a floating IP, or spread across several via DNS/anycast. Sticky sessions pin a client to one backend — convenient, but they break even rebalancing and lose state when that backend dies. Prefer shared state in Redis over stickiness.", "default"),
            ("Trade-offs", "An extra network hop (~1 ms) and another thing to misconfigure. L7 costs more CPU than L4. Naive policies ignore real backend load. Keep the balancer itself stateless so it can scale out.", "default"),
            ("Interview notes", "Expect *where does it sit?*, *how do you avoid a SPOF?*, and *what happens to in-flight requests during a deploy?* — drain the node, then remove it from the pool.", "callout"),
        ],
        "diagrams": [
            ("Clients fan out across healthy backends", "The balancer is the only address clients know.",
             _canvas(_flow([("Clients", "many"), ("Load balancer", "L7 + TLS"), ("App server 1", "healthy")]) +
                     _canvas(_flow([("Load balancer", ""), ("App server 2", "healthy"), ("App server 3", "draining")])))),
            ("L4 vs L7", "Same box, different depth of inspection.",
             _canvas(_ascii("""L4  sees: src ip:port -> dst ip:port        (fast, no parsing)
L7  sees: GET /api/orders HTTP/1.1          (routing, retries, auth)
          Host: api.example.com
          Authorization: Bearer ..."""))),
        ],
        "attributes": [("Layer", "L4 / L7"), ("State", "Stateless"), ("Health checks", "Active + passive"), ("Policies", "RR, least-conn, hash")],
    },
    {
        "category": "core-building-blocks",
        "slug": "cache",
        "name": "Cache",
        "tagline": "Serve repeated reads from memory instead of the database, trading freshness for latency and load.",
        "summary": "A copy of expensive results kept close to the reader, bounded by eviction and TTL rules.",
        "sections": [
            ("What it is", "A cache stores a copy of an expensive result close to the reader. Redis or Memcached is the usual shared cache; the app can also keep a small in-process layer. The payoff is 10–100× lower read latency and a large drop in database load.", "default"),
            ("Patterns", "**Cache-aside** (app reads the cache, on miss loads the DB and fills the cache) is the default. **Read-through** puts the cache in front of the DB. **Write-through** writes both synchronously; **write-behind** batches writes and risks losing recent data. TTLs bound how stale a value can get.", "default"),
            ("Invalidation and failure", "Delete or update the key on write, then let the next read repopulate. Guard against **thundering herds** (many simultaneous misses) with request coalescing or a short lock, and against **hot keys** by sharding the key or adding a local tier. If the cache dies, the database takes the full load — size for it or shed load.", "default"),
            ("Trade-offs", "Stale reads are inherent unless invalidation is exact; memory is expensive; caching adds code paths that only run under load. Cache only what is read far more often than it is written.", "default"),
            ("Interview notes", "The follow-ups are *how do you invalidate?*, *what happens on a cold cache?*, and *how do you avoid a stampede?*", "callout"),
        ],
        "diagrams": [
            ("Cache-aside read path", "A miss costs one database read plus one cache write.",
             _canvas(_flow([("App", "read key"), ("Cache", "hit → return")]) + _note("miss → read database → set key with TTL → return"))),
            ("Write policies", "How far behind the database can a reader be?",
             _canvas(_ascii("""write-through:  app -> cache -> db        (consistent, slower writes)
write-behind:   app -> cache .... async -> db   (fast, can lose data)
cache-aside:    app -> db -> delete key         (next read repopulates)"""))),
        ],
        "attributes": [("Patterns", "Cache-aside, write-through"), ("Eviction", "LRU + TTL"), ("Consistency", "Eventual"), ("Typical hit rate", "80–95%")],
    },
    {
        "category": "core-building-blocks",
        "slug": "cdn",
        "name": "CDN",
        "tagline": "Keep static and cacheable content on edge servers near users, cutting latency and origin load.",
        "summary": "A globally distributed cache reached through DNS or anycast routing, with TTL-based freshness.",
        "sections": [
            ("What it is", "A CDN is a globally distributed cache. Requests are routed to the nearest point of presence (DNS-based or anycast), which serves the object if it holds a fresh copy or fetches it from the origin on a miss.", "default"),
            ("How it works", "The **cache key** decides what counts as the same object — usually path plus selected query parameters and a few headers. TTLs and `Cache-Control`/`ETag` control freshness; `stale-while-revalidate` hides revalidation latency by serving the old copy while refreshing.", "default"),
            ("Invalidation", "Purge by URL or tag, or use **content-hashed filenames** (`app.9f3c1.js`) so each deploy points at new URLs. Hashed names are the most reliable strategy because no purge is needed and old objects age out on their own.", "default"),
            ("Trade-offs", "Cost per GB served, staleness after deploys, and dynamic or personalised content that cannot be cached at the edge (or must be split by cookie or header).", "default"),
            ("Interview notes", "Walk through a global image upload: writes go to object storage, reads go through the CDN with immutable hashed URLs.", "callout"),
        ],
        "diagrams": [
            ("Edge hit vs origin fetch", "Most requests never reach your servers.",
             _canvas(_flow([("User", "nearby"), ("Edge PoP", "hit → serve"), ("Origin", "miss → fetch")]))),
            ("Cache key and freshness", "Everything else is a different object.",
             _canvas(_ascii("""cache key = /assets/app.9f3c1.js
            + Accept-Encoding
ttl       = 1 year (immutable)
miss      = fetch from origin, store at edge"""))),
        ],
        "attributes": [("Content", "Static + cacheable"), ("Routing", "DNS / anycast"), ("Invalidation", "Purge + hashed URLs"), ("Effect", "Latency ↓, origin load ↓")],
    },
    {
        "category": "core-building-blocks",
        "slug": "message-queue",
        "name": "Message Queue",
        "tagline": "Buffer work between producers and consumers so slow or failing consumers never block a request.",
        "summary": "Asynchronous, durable hand-off of work with retries, ordering per partition and dead-letter handling.",
        "sections": [
            ("What it is", "A queue decouples producers from consumers. The producer enqueues a message and returns immediately; consumers pull and process at their own rate. Queues also absorb spikes and make retries a first-class concern.", "default"),
            ("Delivery semantics", "**At-most-once** can lose messages. **At-least-once** can duplicate, so consumers must be idempotent. **Exactly-once** is really *effectively once* and costs ordering and throughput. Most systems choose at-least-once plus idempotency keys.", "default"),
            ("Ordering and scaling", "Order is guaranteed per partition or queue, not globally. Partition by an entity key (user id, order id) so related messages stay ordered, and add consumers up to the partition count — beyond that they idle.", "default"),
            ("Failure handling", "Visibility timeouts return unacknowledged messages to the queue. Retry with exponential backoff, and route poison messages to a **dead-letter queue** after N attempts. Consumer lag is the metric that matters: it tells you the queue is falling behind.", "default"),
            ("Interview notes", "*Why a queue instead of a direct call?* (decoupling, burst absorption) and *what happens if a consumer crashes mid-message?* (redelivery, hence idempotency).", "callout"),
        ],
        "diagrams": [
            ("Producer, queue, consumer group", "Each message goes to exactly one consumer in the group.",
             _canvas(_flow([("Producer", "enqueue"), ("Queue", "partitioned"), ("Consumers", "N workers")]))),
            ("Retry path", "Failures are retried, then parked.",
             _canvas(_ascii("""consume -> process ok -> ack
        -> error     -> nack -> retry (backoff)
        -> 5 errors  -> dead-letter queue -> alert"""))),
        ],
        "attributes": [("Semantics", "At-least-once + idempotency"), ("Ordering", "Per partition"), ("Scaling", "Add consumers"), ("Failure", "DLQ + visibility timeout")],
    },
    {
        "category": "core-building-blocks",
        "slug": "api-gateway",
        "name": "API Gateway",
        "tagline": "One entry point for clients that handles auth, rate limiting, routing and response aggregation.",
        "summary": "A policy layer in front of many services: authenticate, quota, route, observe — but don't put business logic here.",
        "sections": [
            ("What it is", "An API gateway fronts many services behind a single host. It terminates TLS, authenticates requests, applies quotas, routes by path or version, and can aggregate several backend calls into one client response.", "default"),
            ("Responsibilities", "Authentication and authorisation (JWT validation), rate limiting, request validation, routing and versioning, timeouts and retries, observability (request ids, metrics, tracing), and sometimes response caching.", "default"),
            ("Gateway vs load balancer vs proxy", "A load balancer spreads traffic across identical backends. A reverse proxy forwards (and may cache) requests. A gateway adds API-level policy and routing across *different* services. One component often does all three.", "default"),
            ("Trade-offs", "It is a central chokepoint: it must be highly available and must not become a throughput bottleneck. Keep business logic out — policy only — or the gateway turns into a distributed monolith.", "default"),
            ("Interview notes", "Mention per-route timeouts and circuit breaking at the gateway; that is where most cross-cutting concerns belong.", "callout"),
        ],
        "diagrams": [
            ("Single entry point", "Clients know one host; routing happens behind it.",
             _canvas(_flow([("Clients", "web / mobile"), ("API gateway", "auth · quota · route"), ("Services", "orders · users · search")]))),
            ("Request pipeline", "Order matters: reject cheaply before doing work.",
             _canvas(_ascii("""TLS -> authn -> rate limit -> validate -> route -> service
                 |          |            |           |
              401        429          400         502"""))),
        ],
        "attributes": [("Role", "Single entry point"), ("Concerns", "Auth, quotas, routing"), ("HA", "Must be replicated"), ("Anti-pattern", "Business logic inside")],
    },
    {
        "category": "core-building-blocks",
        "slug": "object-storage",
        "name": "Object Storage",
        "tagline": "Durable, cheap storage for blobs (images, video, backups) addressed by key, not by filesystem.",
        "summary": "Buckets of immutable objects served over HTTP, replicated across zones, reached through presigned URLs.",
        "sections": [
            ("What it is", "Object storage (S3, GCS, Azure Blob) stores immutable objects in buckets under a key. There are no directories, no partial writes and no random I/O — you PUT and GET whole objects over HTTP.", "default"),
            ("How it works", "Objects are replicated across availability zones for durability (eleven nines is typical). Large uploads use multipart; downloads are served directly or through a CDN. Access is controlled by bucket policy, IAM roles, or short-lived **presigned URLs**.", "default"),
            ("Trade-offs", "Excellent durability and cost per GB, but higher latency than local disk, no transactions, and expensive listing. Renaming is copy-plus-delete, and small-object workloads pay per-request overhead.", "default"),
            ("Interview notes", "The canonical pattern: the client asks the API for a presigned URL, uploads directly to the bucket, then tells the API the key. Large payloads never touch your app servers.", "callout"),
        ],
        "diagrams": [
            ("Presigned upload", "The API authorises; the bucket receives the bytes.",
             _canvas(_flow([("Client", "1. request URL"), ("API", "2. presign"), ("Bucket", "3. PUT object")]) + _note("4. client reports the key back to the API"))),
            ("Bucket layout", "Flat namespace; the key carries the hierarchy.",
             _canvas(_ascii("""bucket: media-prod
  users/42/avatar.9f3c1.png
  users/42/report-2026-12.pdf
  tmp/uploads/8b21.part      <- multipart in progress"""))),
        ],
        "attributes": [("Model", "Bucket + key"), ("Durability", "Multi-AZ"), ("Access", "IAM + presigned URLs"), ("Use for", "Blobs, backups, media")],
    },
    # ------------------------------------------------------------------ data
    {
        "category": "data-and-storage",
        "slug": "relational-database",
        "name": "Relational Database",
        "tagline": "ACID transactions and SQL over structured data, with indexes that turn scans into lookups.",
        "summary": "Tables, constraints and transactions — still the default choice when correctness matters.",
        "sections": [
            ("What it is", "A relational database stores rows in tables with a schema and enforces constraints. Transactions give atomicity and isolation, which is why money, inventory and anything with invariants lives here.", "default"),
            ("Transactions and isolation", "Isolation levels trade correctness for concurrency. **Read committed** (Postgres default) allows non-repeatable reads; **repeatable read** and **serializable** prevent them at the cost of retries or locking. Know which anomalies each level permits.", "default"),
            ("Indexing", "A B-tree index turns a table scan into O(log n) lookups. Index the columns you filter and join on, mind composite-index column order (leftmost prefix), and remember every index slows writes and costs disk.", "default"),
            ("Scaling", "Vertical first, then **read replicas** for read-heavy traffic, then partitioning or sharding. Writes still funnel through a single primary unless you shard, which is why write-heavy systems eventually leave a single node.", "default"),
            ("Interview notes", "Be ready to justify Postgres over a NoSQL store (transactions, joins, constraints) and to say where it stops scaling.", "callout"),
        ],
        "diagrams": [
            ("B-tree index lookup", "Three comparisons instead of a full scan.",
             _canvas(_ascii("""            [ 40 | 80 ]
           /     |      \\
     [10 20]  [50 60]  [90 95]
        |        |         |
     rows...  rows...   rows...

WHERE id = 55  -> root 40 -> right 80? no -> [50 60] -> row"""))),
            ("Read replicas", "Writes go to the leader; reads spread out.",
             _canvas(_flow([("App", "write"), ("Primary", "leader"), ("Replica A", "read")]) + _flow([("App", "read"), ("Replica B", "lag ~50ms")]))),
        ],
        "attributes": [("Model", "Tables + rows"), ("Guarantees", "ACID"), ("Scale", "Replicas, then shards"), ("Use for", "Money, inventory, relations")],
    },
    {
        "category": "data-and-storage",
        "slug": "key-value-store",
        "name": "Key-Value Store",
        "tagline": "A hash map at cluster scale: O(1) lookups by key, partitioned and replicated across nodes.",
        "summary": "Schema-less, partitioned storage designed around access patterns rather than normal forms.",
        "sections": [
            ("What it is", "A key-value store maps a key to an opaque value with no schema and no joins. DynamoDB, Cassandra and Redis are the common choices; they scale horizontally by partitioning on the key.", "default"),
            ("Data model", "Design around access patterns: choose a **partition key** that spreads load and a **sort key** for range queries inside a partition. You cannot join, so denormalise and duplicate data deliberately.", "default"),
            ("Consistency", "Tunable: strong consistency on a single key via quorum reads and writes (`R + W > N`), or eventual consistency across replicas. Cross-partition operations are not atomic — that is the price of horizontal scale.", "default"),
            ("Trade-offs", "Predictable latency and high write throughput at scale, but weak query flexibility, no joins, and hot partitions if the key is poorly chosen.", "default"),
            ("Interview notes", "*Why not just Postgres?* — write volume and latency at scale; the cost is losing joins and multi-row transactions.", "callout"),
        ],
        "diagrams": [
            ("Partition by key", "The key decides the node; there is no coordinator in the read path.",
             _canvas(_flow([("hash(user_id)", "e.g. 7f3a"), ("Partition 2", "replicas A/B/C"), ("Value", "profile blob")]))),
            ("Quorum reads and writes", "R + W > N guarantees overlap.",
             _canvas(_ascii("""N = 3 replicas
W = 2  write acknowledged by 2 nodes
R = 2  read asks 2 nodes, newest wins
2 + 2 > 3  -> at least one node saw the latest write"""))),
        ],
        "attributes": [("Model", "Key → value"), ("Scale", "Partitioned"), ("Consistency", "Tunable"), ("Trade-off", "No joins")],
    },
    {
        "category": "data-and-storage",
        "slug": "sharding",
        "name": "Sharding",
        "tagline": "Split one dataset across many nodes so no single machine holds or serves everything.",
        "summary": "Horizontal partitioning by a shard key — the step after replicas stop being enough.",
        "sections": [
            ("What it is", "Sharding partitions rows by a **shard key**: each shard holds a disjoint slice of the data. It is how you scale writes and dataset size past one machine, where read replicas only help reads.", "default"),
            ("Choosing a shard key", "Aim for high cardinality and even access. **Hash** the key for uniform distribution (but range queries fan out); **range-partition** for efficient range scans (but watch hot shards). Never shard on a low-cardinality column such as country.", "default"),
            ("Rebalancing", "Adding a shard means moving data. `hash % n` reshuffles almost everything; consistent hashing or fixed virtual shards move only a fraction. Plan the resharding path before you need it.", "default"),
            ("Failure modes", "Hot shards (the celebrity problem), cross-shard joins, and distributed transactions. Most teams delay sharding until a single primary genuinely cannot cope.", "default"),
            ("Interview notes", "*How would you shard a chat app?* — by user or conversation id, and be explicit about which cross-shard query you are accepting.", "callout"),
        ],
        "diagrams": [
            ("One logical table, three shards", "The router picks a shard from the key.",
             _canvas(_flow([("Router", "hash(user_id)"), ("Shard 1", "users 0–33%"), ("Shard 2", "34–66%")]) + _flow([("Router", ""), ("Shard 3", "67–100%")]))),
            ("Range vs hash", "Different queries get cheap.",
             _canvas(_ascii("""range on created_at   shard 1: Jan-Mar   shard 2: Apr-Jun   (fast scans)
hash on user_id        shard 1: 7f..       shard 2: a2..       (even load)
hybrid                 partition by user, sort by time inside"""))),
        ],
        "attributes": [("Goal", "Horizontal scale"), ("Key", "High cardinality"), ("Rebalance", "Virtual shards"), ("Cost", "Cross-shard queries")],
    },
    {
        "category": "data-and-storage",
        "slug": "replication",
        "name": "Replication",
        "tagline": "Keep copies of the same data on several nodes for durability, read scale and failover.",
        "summary": "Leader/follower copies with a deliberate choice between synchronous durability and asynchronous speed.",
        "sections": [
            ("What it is", "Replication copies data from a leader to followers. Reads can be served by followers, and if the leader dies a follower is promoted. It is the cheapest way to survive a node loss.", "default"),
            ("Sync vs async", "**Synchronous** replication acknowledges only after a follower has the write: no data loss, higher latency. **Asynchronous** acknowledges immediately: fast, but a failover can lose recent writes. Semi-synchronous (one sync follower) is the usual compromise.", "default"),
            ("Failover and split brain", "Promotion needs consensus or an external arbiter, otherwise two nodes can both believe they are leader. Fencing tokens, leases and quorum writes prevent split brain; without them you get divergent data that is painful to reconcile.", "default"),
            ("Replication lag", "Followers trail the leader, so follower reads may be stale. Read-your-writes requires either reading from the leader for that user or a session guarantee that pins them.", "default"),
            ("Interview notes", "Say which reads tolerate lag and which do not — a balance check cannot, a profile view can.", "callout"),
        ],
        "diagrams": [
            ("Leader and followers", "All writes go through the leader.",
             _canvas(_flow([("App", "write"), ("Leader", "primary"), ("Follower A", "read")]) + _flow([("App", "read"), ("Follower B", "lag")]))),
            ("Sync vs async", "The ack timing decides what a crash can lose.",
             _canvas(_ascii("""sync:   client -> leader -> follower (fsync) -> ack    ~2 RTT, no loss
async:  client -> leader -> ack ......... follower later  ~1 RTT, may lose
semi:   client -> leader -> 1 follower -> ack            compromise"""))),
        ],
        "attributes": [("Topology", "Leader / follower"), ("Modes", "Sync, async, semi-sync"), ("Risk", "Split brain, lag"), ("Benefit", "Read scale + durability")],
    },
    {
        "category": "data-and-storage",
        "slug": "consistent-hashing",
        "name": "Consistent Hashing",
        "tagline": "Map keys to nodes on a ring so adding or removing a node moves only a small share of keys.",
        "summary": "A hash ring with virtual nodes — the standard answer to cache invalidation storms when a node changes.",
        "sections": [
            ("What it is", "Hash each key and each node onto a ring (0…2³²−1); a key belongs to the first node clockwise. Adding a node only steals keys from its neighbour, instead of reshuffling everything the way `hash % n` does.", "default"),
            ("Virtual nodes", "One position per node gives uneven load. Place many **virtual nodes** per physical node to smooth the distribution, and give bigger machines more vnodes so they take proportionally more keys.", "default"),
            ("Rebalancing", "Adding a node moves roughly 1/n of the keys, taken from its clockwise neighbours only. Removing a node hands its keys to the next node. This is why caches and Dynamo-style stores use it.", "default"),
            ("Trade-offs", "Excellent for caches and partitioned stores, but harder to reason about than modulo, and hot keys still concentrate load no matter how balanced the ring is.", "default"),
            ("Interview notes", "The classic question: *what happens to your cache when a node dies?* — with modulo almost every key misses; with consistent hashing only that node's keys do.", "callout"),
        ],
        "diagrams": [
            ("Keys land on the next node clockwise", "Only one node's keys move when the ring changes.",
             _canvas(_ascii("""             node A (0)
           /            \\
   key k1 ->            node B (90)
        |                   |
     node D (270) ---- node C (180)

k1 hashes to 40 -> walks clockwise -> node B"""))),
            ("Adding a node", "It takes keys from its successor only.",
             _canvas(_ascii("""before: A -> B -> C -> D -> A
add E between B and C:

after:  A -> B -> E -> C -> D -> A
moved:  keys that used to land on C but now hit E  (~1/5)"""))),
        ],
        "attributes": [("Purpose", "Minimal key movement"), ("Variant", "Virtual nodes"), ("Used by", "Dynamo, Cassandra, caches"), ("Movement", "~1/n of keys")],
    },
    # ----------------------------------------------------------- reliability
    {
        "category": "reliability-and-coordination",
        "slug": "rate-limiter",
        "name": "Rate Limiter",
        "tagline": "Cap how many requests a client can make in a window, protecting the system and enforcing fairness.",
        "summary": "Per-key counters or token buckets that return 429 before work is done.",
        "sections": [
            ("What it is", "A rate limiter allows at most N requests per window per key (user, IP, API key) and returns **429** with `Retry-After` when the limit is exceeded. It protects shared resources and enforces plan tiers.", "default"),
            ("Algorithms", "**Fixed window** is simplest but allows a 2× burst across the boundary. **Sliding window** smooths that. **Token bucket** allows bursts up to the bucket size while enforcing a steady refill rate; **leaky bucket** enforces a constant output rate.", "default"),
            ("Distributed limiting", "With many gateway instances, keep counters in Redis with atomic `INCR`/`EXPIRE`, or a Lua script for token buckets. Local-only counters multiply the effective limit by the number of instances.", "default"),
            ("Trade-offs", "Fairness versus burst tolerance; Redis becomes a dependency on the hot path (a small local allowance can absorb most checks); clock skew affects window boundaries.", "default"),
            ("Interview notes", "*How do you rate limit across 20 gateway pods?* — a shared counter in Redis keyed per user, incremented atomically.", "callout"),
        ],
        "diagrams": [
            ("Token bucket", "Bursts are allowed up to the bucket size.",
             _canvas(_ascii("""capacity 10, refill 2/s
t=0.0  tokens 10  -> 6 requests -> tokens 4  (allowed)
t=0.5  tokens 5   -> 7 requests -> 5 allowed, 2 rejected (429)"""))),
            ("Where the check happens", "Reject before doing any work.",
             _canvas(_flow([("Request", "user 42"), ("Limiter", "counter in Redis"), ("Allow", "proceed")]) + _flow([("Request", ""), ("Limiter", "over limit"), ("429", "Retry-After: 1")]))),
        ],
        "attributes": [("Key", "User / IP / API key"), ("Algorithms", "Token bucket, sliding window"), ("Store", "Redis counters"), ("Response", "429 + Retry-After")],
    },
    {
        "category": "reliability-and-coordination",
        "slug": "circuit-breaker",
        "name": "Circuit Breaker",
        "tagline": "Stop calling a failing dependency so failures don't cascade, and recover automatically when it heals.",
        "summary": "A state machine around outbound calls: closed, open, half-open, with fallbacks.",
        "sections": [
            ("What it is", "A circuit breaker wraps calls to a dependency. When failures cross a threshold it **opens** and fails fast instead of waiting on timeouts, then probes with limited traffic before closing again.", "default"),
            ("States", "**Closed** (normal), **open** (reject immediately), **half-open** (allow a few trial requests — success closes, failure reopens). Timeouts alone are not enough: a slow dependency still exhausts your threads.", "default"),
            ("Configuration", "Tune by failure *rate* over a minimum *volume* (for example open above 50% errors once 20+ requests are seen), never on single errors. Pair it with per-call timeouts, bulkheads (separate pools per dependency) and explicit fallbacks.", "default"),
            ("Trade-offs", "Failing fast can hide a dependency that would have recovered; thresholds need tuning per dependency; fallbacks can serve stale data, so make that visible to the user.", "default"),
            ("Interview notes", "*What happens when the payment service is down?* — open the breaker, serve a queued or degraded path, alert, and keep threads from piling up.", "callout"),
        ],
        "diagrams": [
            ("State machine", "Half-open is the probe.",
             _canvas(_ascii("""          failures > threshold
  closed ---------------------> open
    ^                            |
    |  probe ok                  | cooldown expires
    +--------- half-open <-------+"""))),
            ("Cascading failure avoided", "Fail fast instead of queueing.",
             _canvas(_flow([("Service A", "breaker open"), ("Payment", "down"), ("Fallback", "queue + retry")]))),
        ],
        "attributes": [("States", "Closed, open, half-open"), ("Triggers", "Error rate + volume"), ("Pairs with", "Timeouts, bulkheads"), ("Fallback", "Cache / degrade")],
    },
    {
        "category": "reliability-and-coordination",
        "slug": "idempotency",
        "name": "Idempotency",
        "tagline": "Make retries safe: the same request applied twice has the same effect as applying it once.",
        "summary": "Client-supplied keys stored with the response so duplicates return the original result.",
        "sections": [
            ("What it is", "An operation is idempotent when repeating it produces the same result. Networks fail mid-request and clients retry, so without idempotency a retry can double-charge or double-create.", "default"),
            ("Idempotency keys", "The client sends a unique key per logical operation. The server stores key → result (and a lock while the request is in flight). A repeat returns the stored result instead of executing the work again.", "default"),
            ("Storage and expiry", "Persist keys with their response for a bounded window (24 hours is typical), scoped by user + endpoint + key. Use a unique constraint so the check-and-insert is atomic under concurrent retries.", "default"),
            ("Trade-offs", "Extra storage and a lookup per mutating request; concurrent duplicates need a lock or they race; keys must be generated once per operation, not per attempt, or the protection disappears.", "default"),
            ("Interview notes", "*How do you prevent a double payment on retry?* — idempotency key, unique constraint, stored response, and a lock while processing.", "callout"),
        ],
        "diagrams": [
            ("Same key, one effect", "The second attempt replays the stored response.",
             _canvas(_flow([("Client", "key K1"), ("Server", "insert K1 → processing"), ("Result", "charge once")]) + _flow([("Retry", "key K1"), ("Server", "K1 exists → replay"), ("Result", "same response")]))),
            ("Key table", "The unique index is the guarantee.",
             _canvas(_ascii("""idempotency_keys
  user_id | endpoint      | key | status | response | expires_at
  42      | POST /pay     | K1  | done   | {id: 9}  | +24h
  42      | POST /pay     | K2  | locked | -        | +24h"""))),
        ],
        "attributes": [("Scope", "Per logical operation"), ("Store", "DB unique key"), ("Window", "24h typical"), ("Enables", "Safe retries")],
    },
    {
        "category": "reliability-and-coordination",
        "slug": "saga",
        "name": "Saga (Distributed Transactions)",
        "tagline": "Coordinate a multi-service transaction as local steps with compensating undo actions.",
        "summary": "Eventual consistency across services: each step commits locally, and failures trigger compensations.",
        "sections": [
            ("What it is", "A saga breaks a distributed transaction into local transactions, each publishing an event. If a later step fails, earlier steps are undone by **compensations** (refund, release, cancel) — there is no global rollback.", "default"),
            ("Orchestration vs choreography", "**Orchestration** uses a coordinator that calls each step and decides on failure; easier to reason about and to trace. **Choreography** emits events that services react to; looser coupling but harder to follow end to end.", "default"),
            ("Failure and compensation", "Every step needs a defined compensation and must be idempotent, because compensations get retried too. Some steps are not compensatable (an email already sent), so order the steps so irreversible actions happen last.", "default"),
            ("Trade-offs", "No isolation: intermediate states are visible to other readers, so you need business-level states (`PENDING`, `RESERVED`). Two-phase commit gives atomicity but blocks and needs a coordinator; sagas trade atomicity for availability.", "default"),
            ("Interview notes", "*How do you book a flight and a hotel atomically?* — book the flight, book the hotel, and release the flight if the hotel fails.", "callout"),
        ],
        "diagrams": [
            ("Order saga with compensation", "Each step has an undo.",
             _canvas(_flow([("Create order", ""), ("Reserve stock", ""), ("Charge card", "")]) + _note("if charge fails → release stock → cancel order"))),
            ("Orchestration vs choreography", "Who owns the failure decision?",
             _canvas(_ascii("""orchestrator:  saga -> stock -> payment -> shipping   (central control)
choreography:  order.created -> stock.reserved -> payment.ok
               any failure -> *.failed  (each service compensates)"""))),
        ],
        "attributes": [("Atomicity", "Eventual, via compensation"), ("Styles", "Orchestration, choreography"), ("Requirement", "Idempotent steps"), ("vs 2PC", "Availability over isolation")],
    },
]

# Mermaid definitions for components where a real graph reads better than
# ASCII. Appended after the HTML diagrams so both can coexist.
MERMAID_DIAGRAMS = {
    "load-balancer": [
        ("Request fan-out", "Traffic is spread across the pool; unhealthy targets drop out.",
         """flowchart LR
    C[Clients] --> LB[Load balancer<br/>L7 + TLS]
    LB --> A1[App server 1<br/>healthy]
    LB --> A2[App server 2<br/>healthy]
    LB --> A3[App server 3<br/>draining]"""),
    ],
    "cache": [
        ("Cache-aside read path", "A miss costs one database read plus one cache write.",
         """flowchart LR
    App[App] -->|read key| C{Cache}
    C -->|hit| R[Return value]
    C -->|miss| DB[(Database)]
    DB -->|set key + TTL| C"""),
    ],
    "cdn": [
        ("Edge hit vs origin fetch", "Most requests never reach your servers.",
         """flowchart LR
    U[User] --> E{Edge PoP}
    E -->|cache hit| S[Serve from edge]
    E -->|cache miss| O[Origin server]
    O -->|store then serve| E"""),
    ],
    "message-queue": [
        ("Producer, queue, consumer group", "Each message goes to exactly one consumer in the group.",
         """flowchart LR
    P[Producer] --> Q[[Queue<br/>partitioned]]
    Q --> C1[Consumer 1]
    Q --> C2[Consumer 2]
    Q --> C3[Consumer N]"""),
    ],
    "saga": [
        ("Order saga with compensation", "A declined payment releases the reserved stock.",
         """sequenceDiagram
    participant O as Orchestrator
    participant S as Stock
    participant P as Payment
    O->>S: reserve items
    S-->>O: reserved
    O->>P: charge card
    P-->>O: declined
    O->>S: release items
    S-->>O: released"""),
    ],
    "api-gateway": [
        ("Single entry point", "Policy runs before any service sees the request.",
         """flowchart LR
    C[Clients<br/>web / mobile] --> G[API gateway<br/>auth · quota · route]
    G --> S1[Orders]
    G --> S2[Users]
    G --> S3[Search]"""),
    ],
    "object-storage": [
        ("Presigned upload", "The API authorises; the bucket receives the bytes.",
         """flowchart LR
    C[Client] -->|1 request URL| A[API]
    A -->|2 presign| B[(Bucket)]
    C -->|3 PUT object| B
    C -->|4 report key| A"""),
    ],
    "relational-database": [
        ("Writes to the leader, reads from replicas", "Replicas trail the leader, so reads can be stale.",
         """flowchart LR
    W[App writes] --> P[(Primary)]
    P -->|replicate| R1[(Replica A)]
    P -->|replicate| R2[(Replica B)]
    RD[App reads] --> R1
    RD --> R2"""),
    ],
    "key-value-store": [
        ("Key decides the partition", "Quorum reads and writes keep replicas consistent.",
         """flowchart LR
    K[hash key] --> P1[(Partition 1)]
    K --> P2[(Partition 2)]
    K --> P3[(Partition 3)]
    P2 --> RA[(Replica A)]
    P2 --> RB[(Replica B)]
    P2 --> RC[(Replica C)]"""),
    ],
    "sharding": [
        ("Router picks a shard from the key", "Cross-shard queries are the price of scale.",
         """flowchart LR
    A[App] --> R{Router<br/>hash user_id}
    R --> S1[(Shard 1<br/>0-33%)]
    R --> S2[(Shard 2<br/>34-66%)]
    R --> S3[(Shard 3<br/>67-100%)]"""),
    ],
    "replication": [
        ("Leader and followers", "Failover promotes a follower; lag makes reads stale.",
         """flowchart LR
    A[App] -->|write| L[(Leader)]
    L -->|sync| F1[(Follower 1)]
    L -->|async| F2[(Follower 2)]
    R[App reads] --> F1
    R --> F2"""),
    ],
    "consistent-hashing": [
        ("Keys land on the next node clockwise", "Only one node's keys move when the ring changes.",
         """flowchart LR
    A((Node A)) --> B((Node B))
    B --> C((Node C))
    C --> D((Node D))
    D --> A
    K[key k1] -.->|hashes to 40| B"""),
    ],
    "rate-limiter": [
        ("Reject before doing work", "The counter lives in Redis so every gateway pod shares it.",
         """sequenceDiagram
    participant C as Client
    participant G as Gateway
    participant R as Redis
    C->>G: request (user 42)
    G->>R: INCR user:42 (atomic)
    R-->>G: count = 11
    alt over limit
        G-->>C: 429 Retry-After: 1
    else under limit
        G->>G: forward to service
        G-->>C: 200
    end"""),
    ],
    "circuit-breaker": [
        ("Closed, open, half-open", "Half-open lets a few probes through before trusting the dependency again.",
         """stateDiagram-v2
    [*] --> Closed
    Closed --> Open: error rate over threshold
    Open --> HalfOpen: cooldown expires
    HalfOpen --> Closed: probe succeeds
    HalfOpen --> Open: probe fails"""),
    ],
    "idempotency": [
        ("Same key, one effect", "The retry replays the stored response instead of charging again.",
         """sequenceDiagram
    participant C as Client
    participant S as Server
    participant D as Key store
    C->>S: POST /pay (key K1)
    S->>D: insert K1 (locked)
    D-->>S: ok
    S-->>C: charged, result R
    C->>S: retry POST /pay (key K1)
    S->>D: lookup K1
    D-->>S: done, R
    S-->>C: same result R"""),
    ],
}


def seed() -> None:
    app = create_app()
    with app.app_context():
        categories = {}
        for spec in CATEGORIES:
            category = SystemDesignCategory.query.filter_by(slug=spec["slug"]).first()
            if category is None:
                category = SystemDesignCategory(slug=spec["slug"])
                db.session.add(category)
            category.title = spec["title"]
            category.description = spec["description"]
            category.sort_order = spec["sort_order"]
            categories[spec["slug"]] = category

        db.session.flush()

        created = updated = 0
        per_category = {}
        for spec in COMPONENTS:
            category = categories[spec["category"]]
            per_category[category.slug] = per_category.get(category.slug, 0) + 1

            component = SystemDesignComponent.query.filter_by(slug=spec["slug"]).first()
            if component is None:
                component = SystemDesignComponent(slug=spec["slug"])
                db.session.add(component)
                created += 1
            else:
                updated += 1

            component.category_id = category.id
            component.name = spec["name"]
            component.tagline = spec["tagline"]
            component.summary = spec["summary"]
            component.sort_order = per_category[category.slug]
            component.is_published = True

            # Clear and flush first so the (component_id, position) unique
            # constraints do not collide with the rows being replaced.
            component.sections.clear()
            component.diagrams.clear()
            component.attributes.clear()
            db.session.flush()

            component.sections = [
                SystemDesignSection(position=i, title=title, body=body, variant=variant)
                for i, (title, body, variant) in enumerate(spec["sections"])
            ]
            diagrams = [
                SystemDesignDiagram(position=i, title=title, caption=caption, html=markup)
                for i, (title, caption, markup) in enumerate(spec["diagrams"])
            ]
            offset = len(diagrams)
            for i, (title, caption, source) in enumerate(MERMAID_DIAGRAMS.get(spec["slug"], [])):
                diagrams.append(
                    SystemDesignDiagram(
                        position=offset + i,
                        title=title,
                        caption=caption,
                        html="",
                        format="mermaid",
                        source=source,
                    )
                )
            component.diagrams = diagrams
            component.attributes = [
                SystemDesignAttribute(position=i, label=label, value=value)
                for i, (label, value) in enumerate(spec["attributes"])
            ]

        db.session.commit()
        print(f"seeded: {created} created, {updated} updated")


if __name__ == "__main__":
    seed()
    sys.exit(0)
