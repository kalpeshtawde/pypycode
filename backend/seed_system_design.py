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
        "slug": "case-infrastructure",
        "title": "Case Study: Distributed Infrastructure",
        "description": "Concurrency, caching, throttling and database scaling under real traffic.",
        "sort_order": 4,
    },
    {
        "slug": "case-realtime",
        "title": "Case Study: Real-Time & Social",
        "description": "WebSockets, pub/sub, fan-out strategies and sudden traffic spikes.",
        "sort_order": 5,
    },
    {
        "slug": "case-storage",
        "title": "Case Study: Storage, Media & Geospatial",
        "description": "Blob storage, streaming delivery, consistency and spatial indexing.",
        "sort_order": 6,
    },
    {
        "slug": "case-transactions",
        "title": "Case Study: Transactions & Search",
        "description": "ACID, idempotency, distributed locks and indexing under contention.",
        "sort_order": 7,
    },
    {
        "slug": "case-genai",
        "title": "Case Study: GenAI & Agents",
        "description": "Offline vs online pipelines, durable execution, safety and cost control.",
        "sort_order": 8,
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
    {
        "category": "core-building-blocks",
        "slug": "forward-proxy",
        "name": "Forward Proxy",
        "tagline": "Sits in front of clients, forwarding their requests outward and hiding who they are.",
        "summary": "A client-configured intermediary for egress: policy, caching and a single controlled exit IP.",
        "sections": [
            ("What it is", "A forward proxy accepts requests **from clients** and makes them to the internet on the client's behalf, so the origin sees the proxy, not the user. Clients either configure it explicitly (PAC file, env var) or the network intercepts transparently.", "default"),
            ("What it is used for", "Corporate egress control and logging, a stable outbound IP for allow-lists, caching for a whole network, blocking categories of sites, and rate-limiting outbound traffic from a fleet of servers.", "default"),
            ("HTTPS and inspection", "For plain HTTP the proxy can read and cache everything. For HTTPS it normally just tunnels with `CONNECT` and sees only the hostname. Reading inside TLS requires installing a CA on the client (TLS interception) — powerful, and a serious compliance and trust decision.", "default"),
            ("Follow-up questions", "**It goes down?** Run a pool behind a PAC file or an internal VIP; decide fail-open (direct egress) versus fail-closed (no egress) per environment.\n\n**Scaling?** Proxies are stateless for CONNECT tunnels; add instances and keep sticky nothing.\n\n**Is it a security risk?** It sees all egress metadata — lock down admin access and retention.", "default"),
        ],
        "mermaid": [
            ("Clients egress through one controlled exit", "Origins see the proxy IP, not the client.",
             """flowchart LR
    C1[Client A] --> P[Forward proxy<br/>policy + cache]
    C2[Client B] --> P
    P -->|allow| I[Internet]
    P -->|block| X[403]
    I --> O[(Origin)]"""),
        ],
        "attributes": [("Direction", "Client → internet"), ("Configured by", "Client / PAC / network"), ("HTTPS", "CONNECT tunnel, optional inspection"), ("Use", "Egress control, cache, fixed IP")],
    },
    {
        "category": "core-building-blocks",
        "slug": "reverse-proxy",
        "name": "Reverse Proxy",
        "tagline": "Sits in front of your servers so clients talk to it as if it were the origin.",
        "summary": "TLS termination, path routing, caching and compression in one tier — often nginx or Envoy.",
        "sections": [
            ("What it is", "A reverse proxy accepts requests **from the internet** and forwards them to internal upstreams. Clients only ever see the proxy's address, which lets you terminate TLS, hide topology and change backends without touching DNS.", "default"),
            ("Responsibilities", "TLS termination and certificate rotation, routing by host/path, gzip/brotli compression, response caching, header injection (`X-Forwarded-For`), request buffering, retries to a healthy upstream, and WebSocket upgrade handling.", "default"),
            ("Proxy vs load balancer vs gateway", "A **load balancer** spreads traffic across identical backends. A **reverse proxy** forwards and can terminate, cache and transform. An **API gateway** adds API policy (auth, quotas, versioning). In practice nginx or Envoy does all three in one tier.", "default"),
            ("Follow-up questions", "**It is a single point of failure?** Two instances behind a floating IP or anycast, health-checked.\n\n**Global users?** Anycast to the nearest regional proxy tier, which then talks to a regional origin.\n\n**WebSockets and streaming?** Raise idle timeouts, disable buffering for streamed responses, and ensure the proxy supports upgrade.\n\n**DDoS?** The proxy is the natural place for connection limits and rate limits, but volumetric attacks need edge scrubbing upstream of it.", "default"),
        ],
        "mermaid": [
            ("One public entry, many private upstreams", "TLS ends at the proxy; routing happens behind it.",
             """flowchart LR
    U[Clients] -->|HTTPS| RP[Reverse proxy<br/>TLS · route · cache]
    RP --> S1[Orders]
    RP --> S2[Static assets]
    RP --> S3[WebSocket service]
    RP -.->|X-Forwarded-For| S1"""),
            ("Request lifecycle", "The extra hop buys termination, caching and retries.",
             """sequenceDiagram
    participant C as Client
    participant R as Reverse proxy
    participant U as Upstream
    C->>R: TLS handshake
    R->>R: route by path, check cache
    alt cache hit
        R-->>C: cached response
    else cache miss
        R->>U: HTTP (keep-alive pool)
        U-->>R: response
        R-->>C: response + cache headers
    end"""),
        ],
        "attributes": [("Direction", "Internet → servers"), ("Common tools", "nginx, Envoy, HAProxy"), ("Does", "TLS, routing, cache, compression"), ("Must be", "Highly available")],
    },
]


CASE_CATEGORIES = [
    {
        "slug": "case-infrastructure",
        "title": "Case Study: Distributed Infrastructure",
        "description": "Concurrency, caching, throttling and database scaling under real traffic.",
        "sort_order": 4,
    },
    {
        "slug": "case-realtime",
        "title": "Case Study: Real-Time & Social",
        "description": "WebSockets, pub/sub, fan-out strategies and sudden traffic spikes.",
        "sort_order": 5,
    },
    {
        "slug": "case-storage",
        "title": "Case Study: Storage, Media & Geospatial",
        "description": "Blob storage, streaming delivery, consistency and spatial indexing.",
        "sort_order": 6,
    },
    {
        "slug": "case-transactions",
        "title": "Case Study: Transactions & Search",
        "description": "ACID, idempotency, distributed locks and indexing under contention.",
        "sort_order": 7,
    },
    {
        "slug": "case-genai",
        "title": "Case Study: GenAI & Agents",
        "description": "Offline vs online pipelines, durable execution, safety and cost control.",
        "sort_order": 8,
    },
]

CASE_STUDIES = [
    {
        "category": "case-infrastructure",
        "slug": "distributed-rate-limiter",
        "name": "Distributed Rate Limiter",
        "tagline": "Enforce API quotas across data centres without a global lock on every request.",
        "summary": "Token buckets per key, evaluated in the gateway, backed by Redis and degraded to local buckets when Redis is unavailable.",
        "sections": [
            ("Requirements", "Limit per user, API key and IP. Overhead under 5 ms at p99. Must survive the loss of a region. Return **429** with `Retry-After`. Support both a per-tenant limit and a global ceiling.", "default"),
            ("Architecture", "Each gateway evaluates a **token bucket** in Redis with a Lua script so the read-modify-write is atomic. A small in-process allowance (say 5% of the quota) absorbs bursts without a network hop. Regional buckets enforce the local share; a coordinator hands out regional quotas for the global ceiling.", "default"),
            ("Race conditions", "Two options: a single Lua script (`INCR` + `EXPIRE`, or refill-and-consume for token buckets), or optimistic versioning with a retry. Avoid read-then-write in application code. Sliding windows are cheaper with a two-bucket approximation than with a sorted set per user.", "default"),
            ("Follow-up questions", "**Traffic goes up 10×?** Shard Redis by key prefix, add gateways, and keep the local allowance so most requests never touch Redis.\n\n**Global limit?** Two levels: regional buckets sized by a coordinator, plus a slow global counter for the true ceiling — accept a small overshoot rather than a global lock.\n\n**Redis is down?** Fail **open** with local buckets and alert. Failing closed turns a cache outage into a total outage.", "default"),
        ],
        "mermaid": [
            ("Request path", "Local allowance first, Redis only when needed.",
             """flowchart LR
    C[Client] --> G[Gateway]
    G --> L{Local bucket}
    L -->|tokens left| S[Service]
    L -->|exhausted| R[(Redis Lua<br/>atomic refill)]
    R -->|allowed| S
    R -->|denied| X[429 + Retry-After]"""),
        ],
        "attributes": [("Algorithm", "Token bucket"), ("Store", "Redis + Lua"), ("Failure mode", "Fail open"), ("Key", "user / api-key / ip")],
    },
    {
        "category": "case-infrastructure",
        "slug": "url-shortener",
        "name": "URL Shortener",
        "tagline": "Turn long URLs into short codes at a 100:1 read-to-write ratio.",
        "summary": "Range-allocated IDs encoded in base62, a redirect path served almost entirely from cache and CDN.",
        "sections": [
            ("Requirements", "Create a short link and redirect in under 100 ms. Custom aliases. Expiry. Click analytics. Codes must be unique without a global lock; 7 base62 characters give ~3.5 trillion keys.", "default"),
            ("Architecture", "The write path asks an **ID allocator** for a block of ids (1M at a time), encodes them in base62, and inserts. The read path is a cache hit most of the time: CDN or edge cache → Redis → database. Analytics are emitted to a queue, never written on the redirect path.", "default"),
            ("ID generation", "Three viable choices: a range allocator (simple, no collisions), Snowflake-style timestamps (sortable but leaks volume), or hash-and-retry (collision handling on write). Never use `hash(url)` alone — the same URL would collide across tenants.", "default"),
            ("Follow-up questions", "**Reads spike?** The mapping is immutable, so cache aggressively with a long TTL and serve from the edge; the database becomes a cold path.\n\n**Global users?** Geo-route to a regional cache; writes can stay in one region because links are immutable once created.\n\n**Analytics at scale?** Buffer clicks in the queue, aggregate in batches, and accept a few minutes of lag.", "default"),
        ],
        "mermaid": [
            ("Write and read paths", "Writes are rare and serialised through the allocator; reads are cache-first.",
             """flowchart LR
    W[Create] --> A[ID allocator<br/>block of ids]
    A --> E[base62 encode]
    E --> DB[(Links DB)]
    U[Redirect] --> CDN[Edge cache]
    CDN -->|miss| RD[(Redis)]
    RD -->|miss| DB
    U -.->|click event| Q[[Analytics queue]]"""),
        ],
        "attributes": [("Encoding", "base62, 7 chars"), ("Read:write", "~100:1"), ("ID source", "Range allocator"), ("Caching", "Immutable, long TTL")],
    },
    {
        "category": "case-infrastructure",
        "slug": "distributed-cache",
        "name": "Distributed Cache",
        "tagline": "A shared in-memory tier with consistent hashing, replication and sane invalidation.",
        "summary": "Sharded key space on a hash ring, primary/replica per shard, LRU plus TTL, and pub/sub invalidation.",
        "sections": [
            ("Requirements", "Sub-millisecond reads, 99.99% availability, bounded memory with an eviction policy, replication for failover, and a way to invalidate entries when the source of truth changes.", "default"),
            ("Architecture", "Clients hash keys onto a **consistent-hash ring**; each shard has a primary and one replica. Reads go to the primary (or replica for read-heavy keys). Eviction combines **LRU/LFU with TTL**. Writes to the database publish an invalidation event so every node drops the key.", "default"),
            ("Failure behaviour", "Losing a node moves only that node's keys (about 1/N) thanks to the ring. A cache-wide outage pushes full read load onto the database — size for it, or shed load and serve stale data from a local tier. Replication is asynchronous, so a failover can lose the last few writes; that is acceptable for a cache, not for a store.", "default"),
            ("Follow-up questions", "**A single key is hot?** Replicate that key across nodes and add a small client-side cache with a short TTL.\n\n**Cache stampede on expiry?** Request coalescing or a short lock so only one caller recomputes.\n\n**Consistency?** Version the value and reject writes older than what is cached, or use write-through for the critical keys only.", "default"),
        ],
        "mermaid": [
            ("Hash ring with replicas", "Each key lands on one shard; each shard keeps a replica.",
             """flowchart LR
    C[Clients] --> H{Consistent hash ring}
    H --> S1[(Shard 1<br/>primary)]
    H --> S2[(Shard 2<br/>primary)]
    H --> S3[(Shard 3<br/>primary)]
    S1 -.-> R1[(Replica)]
    S2 -.-> R2[(Replica)]
    S3 -.-> R3[(Replica)]
    DB[(Database)] -.->|invalidate| H"""),
        ],
        "attributes": [("Placement", "Consistent hashing"), ("Eviction", "LRU / LFU + TTL"), ("Replication", "Async, 1 replica"), ("Invalidation", "Pub/sub")],
    },
    {
        "category": "case-infrastructure",
        "slug": "distributed-job-scheduler",
        "name": "Distributed Job Scheduler",
        "tagline": "Run millions of delayed and recurring jobs without losing or duplicating work.",
        "summary": "Time-bucketed queues, leased workers with heartbeats, and idempotent handlers so retries are safe.",
        "sections": [
            ("Requirements", "Schedule one-off jobs (run at T) and recurring jobs (cron). At-least-once delivery, no lost jobs, bounded duplicate execution, and visibility into failures.", "default"),
            ("Architecture", "A **scheduler** (single active instance, elected) scans a time index and pushes due jobs into per-priority queues. Workers **lease** a job with a visibility timeout, run it, and acknowledge. A heartbeat renews the lease; a crashed worker's lease expires and the job is redelivered. Recurring jobs are materialised as the next occurrence after each success.", "default"),
            ("Exactly-once is a lie", "You get at-least-once plus idempotent handlers. Give every job a stable idempotency key (job id + attempt-independent payload hash) and make the side effect conditional on it. For non-idempotent actions, store an execution marker before the effect and check it on retry.", "default"),
            ("Follow-up questions", "**Millions of jobs?** Shard by time bucket and by tenant; use a sorted set or a partitioned log rather than polling one table.\n\n**Worker crash mid-job?** Lease expiry plus redelivery — this is why handlers must be idempotent.\n\n**Scheduler failover?** Leader election with a lease; the standby takes over and re-scans a small look-back window.", "default"),
        ],
        "mermaid": [
            ("Scheduling and execution", "The lease is what makes crashes recoverable.",
             """flowchart LR
    S[Scheduler<br/>leader] -->|due jobs| Q[[Priority queues]]
    Q --> W1[Worker 1]
    Q --> W2[Worker 2]
    W1 -->|lease + heartbeat| L[(Lease store)]
    W1 -->|ack| S
    W2 -->|crash| L
    L -->|lease expired| Q"""),
        ],
        "attributes": [("Delivery", "At-least-once"), ("Safety", "Idempotent handlers"), ("Recovery", "Lease + heartbeat"), ("Scheduler", "Leader elected")],
    },
    {
        "category": "case-realtime",
        "slug": "chat-application",
        "name": "Chat Application",
        "tagline": "Persistent connections, ordered per-conversation messages and offline catch-up.",
        "summary": "WebSocket gateways with a session registry, per-conversation logs, and push notifications for offline devices.",
        "sections": [
            ("Requirements", "1:1 and group chat, ordering within a conversation, presence, read receipts, offline delivery, and message history. Group sizes range from 2 to thousands.", "default"),
            ("Architecture", "Clients hold a **WebSocket** to a gateway. A session registry (Redis) maps user → gateway so any node can route to a connected user. Messages are appended to a per-conversation log with a monotonic sequence; fan-out to group members is done by the delivery service, not the sender. Offline users get a push and a backlog fetch on reconnect.", "default"),
            ("Ordering and receipts", "Order by the per-conversation sequence, never by wall-clock time. Deliveries and reads are separate events written back to the log, so receipts are eventually consistent and can be batched. Presence is a heartbeat with a TTL, not a database row.", "default"),
            ("Follow-up questions", "**10× connections?** Shard gateways and the session registry; keep connections stateless apart from the socket.\n\n**Global users?** Regional clusters with a cross-region relay for messages between regions.\n\n**Presence storms?** Debounce and batch presence updates; treat it as a best-effort signal, not a guarantee.", "default"),
        ],
        "mermaid": [
            ("Message path", "The registry is what lets any gateway deliver to any user.",
             """sequenceDiagram
    participant A as Alice (WS)
    participant G1 as Gateway 1
    participant R as Session registry
    participant L as Conversation log
    participant G2 as Gateway 2
    participant B as Bob (WS)
    A->>G1: send message
    G1->>L: append (seq = 42)
    G1->>R: where is Bob?
    R-->>G1: gateway 2
    G1->>G2: deliver seq 42
    G2-->>B: message"""),
        ],
        "attributes": [("Transport", "WebSockets"), ("Ordering", "Per-conversation seq"), ("Registry", "Redis user→gateway"), ("Offline", "Push + backlog")],
    },
    {
        "category": "case-realtime",
        "slug": "social-media-news-feed",
        "name": "Social Media News Feed",
        "tagline": "Precompute timelines for normal users, merge at read time for celebrities.",
        "summary": "Hybrid fan-out: write-time fan-out for the many, read-time merge for the few accounts with millions of followers.",
        "sections": [
            ("Requirements", "Feed of posts from accounts you follow, ordered by recency or rank, low latency, and no write amplification explosion when a celebrity posts.", "default"),
            ("Architecture", "**Fan-out on write** for ordinary accounts: a post is pushed into followers' timeline caches. **Fan-out on read** for celebrities: their posts are stored once and merged into the reader's feed at request time. Most systems run both and mark accounts as celebrity above a follower threshold.", "default"),
            ("Storage and ranking", "Keep the top N entries per timeline in Redis, page deeper history from a wide-column store. Ranking runs at read time over the candidate set; precomputed feeds store ids, not full posts, so a post edit does not require rewriting every timeline.", "default"),
            ("Follow-up questions", "**A celebrity posts?** Read-time merge, so the write cost stays O(1) instead of O(followers).\n\n**Traffic spikes?** Serve the cached feed from the edge; degrade ranking to recency under load.\n\n**Deletes and edits?** Store ids and filter at read; tombstones for deleted posts, resolved in the merge step.", "default"),
        ],
        "mermaid": [
            ("Hybrid fan-out", "The threshold decides write amplification versus read cost.",
             """flowchart LR
    P[New post] --> T{Author followers}
    T -->|< threshold| F[Fan-out to follower timelines]
    T -->|celebrity| S[(Single post row)]
    F --> C[(Timeline cache)]
    U[Reader] --> C
    U --> M[Merge celebrity posts]
    S --> M
    M --> R[Ranked feed]"""),
        ],
        "attributes": [("Strategy", "Hybrid fan-out"), ("Cache", "Top N per timeline"), ("Ranking", "Read-time"), ("Celebrities", "Read-time merge")],
    },
    {
        "category": "case-realtime",
        "slug": "scalable-notification-system",
        "name": "Scalable Notification System",
        "tagline": "Multi-channel delivery with priorities, deduplication and retries that do not spam users.",
        "summary": "Per-channel priority queues, a dedupe window, provider failover and a dead-letter queue for poison messages.",
        "sections": [
            ("Requirements", "Push, SMS, email and in-app. Priority (OTP before marketing). Respect user preferences and quiet hours. Deduplicate within a window. Retry transient failures; never retry a hard bounce forever.", "default"),
            ("Architecture", "An API validates the request, checks preferences and a **dedupe key** (user + template + window), then enqueues per channel and priority. Workers call providers with timeouts; failures go to a retry queue with backoff, then to a **dead-letter queue**. Delivery receipts update status.", "default"),
            ("Deduplication and retries", "The dedupe key lives in Redis with a TTL equal to the window; the insert must be atomic (`SET NX`). Retries are classified: 4xx from a provider is usually permanent, 5xx and timeouts are transient. Cap attempts and alert on DLQ growth rather than retrying silently.", "default"),
            ("Follow-up questions", "**A marketing blast?** Separate low-priority queues so OTPs never queue behind it.\n\n**Provider outage?** Failover to a secondary provider per channel; keep templates provider-agnostic.\n\n**Exactly-once?** You get at-least-once delivery with dedupe at the edge; the user-visible guarantee is 'no duplicate within the window'.", "default"),
        ],
        "mermaid": [
            ("Priority queues per channel", "Isolation is what protects critical messages.",
             """flowchart LR
    A[Notification API] --> D{Dedupe + prefs}
    D -->|critical| Q1[[Push - high]]
    D -->|normal| Q2[[Email - normal]]
    D -->|bulk| Q3[[SMS - low]]
    Q1 --> W[Workers]
    Q2 --> W
    Q3 --> W
    W -->|transient fail| RT[Retry with backoff]
    RT -->|exhausted| DLQ[[Dead-letter]]"""),
        ],
        "attributes": [("Channels", "Push, SMS, email, in-app"), ("Isolation", "Per-channel queues"), ("Dedupe", "Redis SET NX + TTL"), ("Failures", "Backoff then DLQ")],
    },
    {
        "category": "case-storage",
        "slug": "cloud-file-storage",
        "name": "Cloud File Storage",
        "tagline": "Chunked, deduplicated storage with metadata in a database and bytes in object storage.",
        "summary": "Content-addressed chunks for dedupe, a metadata service for the tree, and delta sync for devices.",
        "sections": [
            ("Requirements", "Upload and download large files, sync across devices, version history, sharing, and conflict resolution when two devices edit offline.", "default"),
            ("Architecture", "Split files into **chunks** (4–8 MB), hash each chunk, and store it in a block store keyed by hash — identical chunks are stored once. A metadata service keeps the file tree, versions and chunk lists. Clients sync by comparing chunk hashes, uploading only missing ones.", "default"),
            ("Conflicts and deletes", "Two writers can produce two versions; keep both as versions and surface a conflict rather than silently overwriting. Deletes are tombstones so other devices learn about them. Garbage collection removes unreferenced chunks after a grace period.", "default"),
            ("Follow-up questions", "**Metadata becomes the bottleneck?** Shard by user or workspace; the block store already scales independently.\n\n**Large files?** Multipart, parallel chunks, resumable uploads.\n\n**Dedupe is a privacy risk?** Hash with a per-tenant salt so one tenant cannot detect another's content.", "default"),
        ],
        "mermaid": [
            ("Metadata vs bytes", "The two stores scale for different reasons.",
             """flowchart LR
    C[Client] -->|chunk hashes| M[(Metadata DB)]
    C -->|missing chunks| B[(Block store<br/>content addressed)]
    M --> T[File tree + versions]
    B --> S[Chunks by hash]
    C2[Second device] -->|compare hashes| M
    C2 -->|download deltas| B"""),
        ],
        "attributes": [("Chunking", "4-8 MB, hashed"), ("Dedupe", "Content addressed"), ("Conflicts", "Keep versions"), ("Deletes", "Tombstones + GC")],
    },
    {
        "category": "case-storage",
        "slug": "video-streaming-platform",
        "name": "Video Streaming Platform",
        "tagline": "Upload, transcode into adaptive bitrate renditions, and stream through a CDN tier.",
        "summary": "A transcoding DAG per upload, HLS/DASH manifests per title, multi-tier CDN caching and batched view counting.",
        "sections": [
            ("Requirements", "Upload and process video, play on any device and bandwidth, start fast, and count views without melting the database. Live is a separate mode.", "default"),
            ("Architecture", "Upload lands in object storage and triggers a **transcoding DAG**: split into segments, encode each resolution/bitrate in parallel, package into HLS/DASH with a manifest. Outputs are written back to storage and published to the CDN. Playback fetches the manifest, then segments from the nearest edge.", "default"),
            ("Adaptive bitrate and CDN", "The player switches renditions based on measured throughput. The CDN is tiered: edge → regional → origin, so a viral title is pulled from origin once per region. Pre-warm popular titles before a release.", "default"),
            ("Follow-up questions", "**A video goes viral?** Edge caching plus pre-warming; origin sees a tiny fraction of requests.\n\n**Transcoding cost?** Per-title encoding (simple videos get cheaper ladders) and spot capacity for batch work.\n\n**View counts?** Emit playback events to a queue, aggregate in windows, and treat the number as eventually consistent.", "default"),
        ],
        "mermaid": [
            ("Transcoding pipeline", "Each rendition is an independent branch of the DAG.",
             """flowchart LR
    U[Upload] --> O[(Object storage)]
    O --> Q[[Transcode queue]]
    Q --> P1[Segment + 360p]
    Q --> P2[Segment + 720p]
    Q --> P3[Segment + 1080p]
    P1 --> PKG[Package HLS/DASH]
    P2 --> PKG
    P3 --> PKG
    PKG --> CDN[CDN tiers]
    CDN --> V[Player]"""),
        ],
        "attributes": [("Pipeline", "Transcoding DAG"), ("Streaming", "HLS / DASH"), ("Caching", "Edge → regional → origin"), ("Views", "Async, batched")],
    },
    {
        "category": "case-storage",
        "slug": "ride-sharing-service",
        "name": "Ride-Sharing Service",
        "tagline": "Match riders and drivers from a live geospatial index, and make the accept step atomic.",
        "summary": "In-memory spatial cells (H3/geohash) for nearby drivers, a matching loop that expands its radius, and a conditional update so only one driver wins a trip.",
        "sections": [
            ("Requirements", "Drivers report location every 1–2 seconds. Match within seconds, expanding the radius. Never assign one driver to two riders. Handle driver and rider cancellations.", "default"),
            ("Architecture", "A **location service** keeps driver positions in memory in spatial cells (H3 or geohash) with a short TTL. The matching service queries neighbouring cells, ranks candidates (ETA, rating), and offers the trip. The accept is a **conditional update** on the driver row (`status = available`), so the first writer wins.", "default"),
            ("Concurrency and correctness", "Do not hold a lock while calling the driver's phone. Offer with a timeout, then release. The trip state machine (`requested → offered → accepted → started → completed`) makes retries safe. Location writes are fire-and-forget; losing one update costs a slightly stale ETA, not correctness.", "default"),
            ("Follow-up questions", "**City-scale traffic?** Partition by city; a trip never crosses a partition.\n\n**Surge?** Pricing reads a demand heatmap built from the same location stream.\n\n**Global?** Independent regional deployments; cross-region trips are out of scope by design.", "default"),
        ],
        "mermaid": [
            ("Matching flow", "The conditional update is the concurrency guarantee.",
             """sequenceDiagram
    participant R as Rider
    participant M as Matching
    participant G as Geo index
    participant D as Driver
    R->>M: request trip
    M->>G: nearby drivers (cell + neighbours)
    G-->>M: candidates
    M->>D: offer (timeout 15s)
    D-->>M: accept
    M->>M: conditional update status=on_trip
    M-->>R: driver assigned"""),
        ],
        "attributes": [("Index", "H3 / geohash cells"), ("Location TTL", "1-2s updates"), ("Accept", "Conditional update"), ("Partition", "By city")],
    },
    {
        "category": "case-transactions",
        "slug": "payment-processing-system",
        "name": "Payment Processing System",
        "tagline": "Move money exactly once, with a ledger that can be reconciled against the provider.",
        "summary": "Idempotency keys on every write, double-entry ledger entries, an outbox for provider calls, and a nightly reconciliation job.",
        "sections": [
            ("Requirements", "Never double-charge. Survive timeouts where the provider may or may not have succeeded. Keep an auditable ledger. Handle refunds and partial captures. Reconciliation must explain every cent.", "default"),
            ("Architecture", "The API takes an **idempotency key** and writes a payment record with a unique constraint. The ledger uses **double-entry** rows (debit + credit) so balances are derived, never mutated. A provider call is dispatched from an outbox so a crash cannot lose it; the webhook and the polling job both converge on the same state machine.", "default"),
            ("Timeouts and retries", "A timeout is an **unknown**, not a failure: retry with the same idempotency key and let the provider deduplicate. State transitions are monotonic (`authorized → captured → settled`); late or duplicate webhooks are ignored by comparing the state version. Reconciliation compares provider settlement files against ledger entries and flags mismatches.", "default"),
            ("Follow-up questions", "**Provider is down?** Queue the call, retry with backoff, and surface a pending state instead of failing the user.\n\n**Scale?** Shard the ledger by account; keep the ledger append-only.\n\n**Fraud?** Async scoring hooks before capture, never on the critical path.", "default"),
        ],
        "mermaid": [
            ("Exactly-once payment", "The idempotency key and the unique constraint do the work.",
             """sequenceDiagram
    participant C as Client
    participant P as Payment API
    participant L as Ledger
    participant X as Provider
    C->>P: POST /pay (key K1)
    P->>L: insert payment K1 (unique)
    P->>X: authorize (key K1)
    X-->>P: timeout
    P-->>C: pending
    C->>P: retry (key K1)
    P->>L: lookup K1
    L-->>P: existing payment
    P->>X: authorize (same key)
    X-->>P: already authorized
    P-->>C: same result"""),
        ],
        "attributes": [("Idempotency", "Client key + unique index"), ("Ledger", "Double-entry, append-only"), ("Provider calls", "Outbox + retries"), ("Reconciliation", "Nightly file compare")],
    },
    {
        "category": "case-transactions",
        "slug": "ticket-booking-system",
        "name": "Ticket Booking System",
        "tagline": "Sell the same seat once under a burst of simultaneous buyers.",
        "summary": "A waiting room in front of the sale, short-lived seat leases, and a payment saga that releases the lease on failure.",
        "sections": [
            ("Requirements", "No double booking. Survive a 100k-user burst when tickets go on sale. Holds must expire so abandoned carts release seats. Payment can fail after the seat is held.", "default"),
            ("Architecture", "A **virtual waiting room** issues tokens at a controlled rate so the booking service sees a manageable queue instead of a thundering herd. Seat selection takes a **lease** with a TTL (say 10 minutes) via a conditional insert. Payment runs as a saga: on failure the lease is released; on success the seat becomes sold.", "default"),
            ("Locking strategy", "Pessimistic row locks serialise a hot seat but hold database connections; optimistic compare-and-set retries on conflict. For seat maps, a lease table with a unique constraint on `(event, seat)` and an expiry column gives both safety and automatic release.", "default"),
            ("Follow-up questions", "**Traffic spikes at on-sale time?** Waiting room plus rate limiting; the database only sees admitted users.\n\n**User abandons the cart?** TTL reaper releases the lease and notifies the queue.\n\n**Payment succeeded but the seat was released?** Refund via the saga; keep the payment idempotent so the retry is safe.", "default"),
        ],
        "mermaid": [
            ("Booking flow", "The lease is the concurrency control; the saga handles payment failure.",
             """sequenceDiagram
    participant U as User
    participant W as Waiting room
    participant B as Booking
    participant S as Seat store
    participant P as Payment
    U->>W: join queue
    W-->>U: admit (token)
    U->>B: select seat
    B->>S: lease seat (TTL 10m)
    S-->>B: leased
    B->>P: charge
    alt payment ok
        P-->>B: captured
        B->>S: mark sold
        B-->>U: confirmed
    else payment failed
        P-->>B: declined
        B->>S: release lease
        B-->>U: try again
    end"""),
        ],
        "attributes": [("Admission", "Virtual waiting room"), ("Seat safety", "Lease with TTL"), ("Payment", "Saga + compensation"), ("Expiry", "Reaper job")],
    },
    {
        "category": "case-genai",
        "slug": "multi-tenant-rag-assistant",
        "name": "Multi-Tenant RAG Assistant",
        "tagline": "Ingest documents offline, answer questions online with ACL filtering and citations.",
        "summary": "Two pipelines: ingestion (parse, chunk, embed, version) and serving (ACL filter, hybrid retrieval, rerank, grounded answer).",
        "sections": [
            ("Requirements", "Tenants must never see each other's documents. Answers must cite sources. Document updates and deletions must take effect promptly. Latency budget for the answer, not just retrieval.", "default"),
            ("Offline ingestion", "Parse (PDF/HTML/DOCX) → **chunk** with overlap and metadata (tenant, doc id, version, page) → **embed** → index into both a vector store and a keyword index. Re-ingestion creates a new version; deletions write a **tombstone** and a compaction job removes the vectors.", "default"),
            ("Online serving", "Authenticate, resolve the caller's **ACL**, filter candidates by tenant and permission *before* ranking, then run **hybrid retrieval** (vector + BM25), rerank the top N, and generate with the retrieved chunks as context. Citations map answer spans to chunk ids, so every claim is traceable.", "default"),
            ("Follow-up questions", "**Corpus grows?** Incremental indexing and per-tenant namespaces; shard the vector index when it stops fitting one node.\n\n**Latency too high?** Cache frequent queries, use a smaller reranker, and stream the answer.\n\n**A document is deleted?** Tombstone immediately (filter at query time), compact vectors asynchronously.", "default"),
        ],
        "mermaid": [
            ("Two pipelines", "Offline work never blocks a query; serving only reads the index.",
             """flowchart LR
    subgraph ingest [Offline]
        D[Documents] --> P[Parse]
        P --> C[Chunk + metadata]
        C --> E[Embed]
        E --> VI[(Vector index)]
        C --> KI[(Keyword index)]
    end
    subgraph serve [Online]
        Q[Question] --> A[ACL filter]
        A --> H[Hybrid retrieve]
        VI --> H
        KI --> H
        H --> RR[Rerank]
        RR --> L[LLM + citations]
    end"""),
        ],
        "attributes": [("Ingestion", "Offline, versioned"), ("Retrieval", "Hybrid vector + BM25"), ("Isolation", "Tenant + ACL filter"), ("Answers", "Cited to chunks")],
    },
    {
        "category": "case-genai",
        "slug": "enterprise-agentic-system",
        "name": "Enterprise Tool-Using Agent",
        "tagline": "Durable multi-step execution with least-privilege tools and a hard stop for irreversible actions.",
        "summary": "An event-sourced workflow that replays after a crash, a typed tool gateway, idempotent write actions, loop detection and budgets.",
        "sections": [
            ("Requirements", "Plan and execute multi-step tasks across internal tools. Survive worker crashes without repeating side effects. Enforce least privilege per user. Detect loops. Cap tokens and cost. Require approval for irreversible actions.", "default"),
            ("Durable execution", "Model each step as an **event** in a journal (`planned`, `tool_called`, `tool_result`, `approved`). A worker crash resumes by replaying the journal, not by re-planning. Each tool call carries an **idempotency key** derived from the step id, so a replay cannot double-charge or double-send.", "default"),
            ("Safety and control", "The tool gateway validates a typed schema, checks the caller's scopes, and records the call. **Loop detection** hashes the (plan, observation) state and aborts on repeats. A budget counter decrements per step and halts the run. Irreversible actions block on human approval with a timeout.", "default"),
            ("Follow-up questions", "**Worker dies mid-run?** Replay from the journal; already-completed steps are skipped via their idempotency keys.\n\n**Cost blows up?** Per-run budgets, smaller models for planning, and caching tool results.\n\n**A tool misbehaves?** The gateway is the single choke point — revoke the scope and replay with a different plan.", "default"),
        ],
        "mermaid": [
            ("Durable step lifecycle", "Only committed steps are replayed; side effects are keyed.",
             """stateDiagram-v2
    [*] --> Planned
    Planned --> AwaitingApproval: irreversible tool
    AwaitingApproval --> Running: approved
    Planned --> Running: safe tool
    Running --> Committed: result journalled
    Running --> Failed: error
    Failed --> Running: retry (same key)
    Committed --> Planned: next step
    Committed --> [*]: done"""),
        ],
        "attributes": [("Execution", "Event-sourced journal"), ("Tools", "Typed gateway + scopes"), ("Writes", "Idempotency per step"), ("Guardrails", "Budgets, loop detection, HITL")],
    },
    {
        "category": "case-genai",
        "slug": "llm-eval-guardrails-harness",
        "name": "LLM Evaluation & Guardrails Harness",
        "tagline": "Route prompts by cost and latency, guard the input and output, and prove quality with calibrated evals.",
        "summary": "A router that picks the cheapest adequate model, deterministic plus judge-based evals, input/output guardrails, and tracing for non-deterministic outputs.",
        "sections": [
            ("Requirements", "Control cost and latency per request class. Block unsafe input and output. Detect regressions before a prompt or model change ships. Explain why a specific answer was produced.", "default"),
            ("Routing and guards", "The **router** classifies the request (task type, length, tenant tier) and picks a model tier; a cascade escalates to a larger model only when the cheap answer fails a check. **Guardrails** run on input (PII, injection) and output (schema, toxicity, grounding) before the response is returned.", "default"),
            ("Evaluation", "Two tiers: **deterministic checks** (schema validity, citations exist, exact-match for structured tasks) and **calibrated LLM judges** scored against a golden set with agreement measured against humans. Offline batch evals gate every prompt change; online sampling catches drift. Traces store prompt, model, tokens, retrieval ids and the judge score.", "default"),
            ("Follow-up questions", "**Judge is unreliable?** Measure agreement with human labels, keep a golden set, and prefer deterministic checks wherever possible.\n\n**Cost per request?** Cascade small → large, cache identical prompts, and route by tenant tier.\n\n**A bad prompt ships?** Shadow traffic and an eval gate in CI; roll back by prompt version.", "default"),
        ],
        "mermaid": [
            ("Request pipeline", "Cheap path first; escalation only on failure.",
             """flowchart LR
    Q[Request] --> GI[Input guardrails]
    GI --> R{Router}
    R -->|simple| S[Small model]
    R -->|complex| L[Large model]
    S --> GO[Output guardrails]
    L --> GO
    GO -->|fails check| L
    GO --> A[Answer + trace]
    A -.->|sample| EV[Eval pipeline]
    EV -.->|regression gate| R"""),
        ],
        "attributes": [("Routing", "Cascade small → large"), ("Guards", "Input + output"), ("Evals", "Deterministic + judges"), ("Observability", "Traces per request")],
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
        for spec in COMPONENTS + CASE_STUDIES:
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
                for i, (title, caption, markup) in enumerate(spec.get("diagrams", []))
            ]
            offset = len(diagrams)
            mermaid_specs = list(spec.get("mermaid", [])) + list(MERMAID_DIAGRAMS.get(spec["slug"], []))
            for i, (title, caption, source) in enumerate(mermaid_specs):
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
