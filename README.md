# Grafo

A JSON model format for system architecture and flow diagrams, optimized for LLM reasoning and hierarchical visualization.

**Version:** 0.3

## Design Goals

1. **LLM-native** — JSON structure that models can reliably read, reason about, write, diff, and validate
2. **Encapsulated** — nodes are self-contained with properties clearly attributed to them; internal structure is independent of placement in the hierarchy
3. **Scalable** — nested nodes and multi-file composition support complex systems without flat-list sprawl
4. **Interoperable** — deterministic conversion to visual formats (Mermaid, D2, Graphviz, SVG)
5. **Extensible** — freeform metadata and `x-` extension fields for domain-specific attributes

## Core Concepts

### Nodes

Nodes are the primary building blocks. A node can be a leaf (a single entity) or a container (enclosing child nodes). Nodes are organized as maps keyed by a unique identifier within their scope. Node keys must be kebab-case (`^[a-z0-9][a-z0-9-]*$`). Dots are forbidden because `.` is the path separator in edge references.

```json
{
  "gateway": {
    "title": "API Gateway",
    "type": "gateway",
    "tags": ["infrastructure", "public-facing"],
    "metadata": { "owner": "platform-team", "sla": "99.99%" }
  }
}
```

### Containment

Child nodes live inside their parent's `nodes` map. A node is a container if and only if it has a `nodes` field — the `type` field is semantic (what the thing *is*), not structural. This provides locality — related nodes are adjacent — and encapsulation — a node's internals don't reference its position in the hierarchy.

```json
{
  "platform": {
    "title": "Platform",
    "type": "system",
    "nodes": {
      "gateway": { "title": "API Gateway", "type": "gateway" },
      "auth": { "title": "Auth Service", "type": "service" },
      "db": { "title": "User DB", "type": "database" }
    }
  }
}
```

### Edges

Edges are directed connections between nodes. Like nodes, they are organized as maps keyed by a unique identifier. They are scoped to the level that owns the relationship:

- **Internal edges** — connections between siblings within the same container. Use node keys directly.
- **Cross-boundary edges** — connections between nodes in different containers. Defined at the lowest common ancestor. Use dot-path notation relative to that scope.

```json
{
  "backend": {
    "title": "Backend",
    "nodes": {
      "api": { "title": "API Server" },
      "auth": { "title": "Auth Service" }
    },
    "edges": {
      "api-auth": { "from": "api", "to": "auth", "label": "authenticate", "type": "request" }
    }
  },
  "data": {
    "title": "Data Layer",
    "nodes": {
      "db": { "title": "PostgreSQL", "type": "database" }
    }
  },
  "edges": {
    "api-db": { "from": "backend.api", "to": "data.db", "type": "query" }
  }
}
```

Moving `backend` elsewhere requires no changes to its internal edges. Cross-boundary edges are coupled to hierarchy at the parent scope — when a subtree moves, the parent's edges must be updated. This is the same tradeoff as import paths in code: the coupling is explicit, localized, and owned by the party performing the composition.

The lowest-common-ancestor rule is a modeling guideline, not a validation constraint. Placing an edge higher than necessary is valid but reduces encapsulation.

### Multi-File Composition

Large systems split into files using `$ref`. When `$ref` is present, all other fields on that node are ignored. Paths are resolved relative to the referencing file. Circular `$ref` chains are forbidden.

```json
{
  "version": "0.3",
  "id": "production-system",
  "title": "Production System",
  "nodes": {
    "clients": { "$ref": "./clients.grafo.json" },
    "backend": { "$ref": "./backend.grafo.json" },
    "data": { "$ref": "./data.grafo.json" }
  },
  "edges": {
    "web-gw": { "from": "clients.web", "to": "backend.gateway" },
    "users-pg": { "from": "backend.users", "to": "data.postgres" }
  }
}
```

When a `$ref` is resolved, all document fields except `version`, `id`, and `description` become the node's fields. The key in the parent's `nodes` map becomes the node's ID, superseding the referenced document's `id`.

Each referenced file must be a valid Grafo document.

## Document Structure

Grafo files use the `.grafo.json` extension. The `version` field is required in all files. A Grafo document is itself the root container node, with additional document-level fields (`version`, `id`, `description`).

```json
{
  "version": "0.3",
  "id": "diagram-id",
  "title": "Human-Readable Title",
  "description": "Purpose of this diagram",
  "direction": "TD",
  "nodes": { ... },
  "edges": { ... }
}
```

### Top-Level Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `version` | string | yes | Grafo format version (currently `"0.3"`) |
| `id` | string | yes | Unique identifier (`^[a-z0-9][a-z0-9-]*$`) |
| `title` | string | yes | Display title |
| `description` | string | no | Purpose and context |
| `type` | string | no | Semantic type (see Common Types) |
| `tags` | array | no | Classification tags for querying and filtering |
| `direction` | enum | no | Layout direction: `TD`, `LR`, `BT`, `RL`. Default: `TD` |
| `metadata` | object | no | Freeform domain attributes |
| `nodes` | object | no | Map of node key → node definition |
| `edges` | object | no | Map of edge key → edge definition |

### Node Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `title` | string | yes | Display text |
| `type` | string | no | Semantic type (see Common Types) |
| `tags` | array | no | Classification tags for querying and filtering |
| `direction` | enum | no | Layout direction override for this container's children |
| `metadata` | object | no | Freeform domain attributes |
| `nodes` | object | no | Child nodes (makes this a container) |
| `edges` | object | no | Edges at this scope |
| `$ref` | string | no | Path to external Grafo file (**exclusive** — all other fields ignored) |

### Edge Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `from` | string | yes | Source node reference |
| `to` | string | yes | Target node reference |
| `label` | string | no | Edge label |
| `type` | string | no | Semantic relationship type (see Common Types). Default rendering: solid arrow |
| `tags` | array | no | Classification tags for querying and filtering |
| `metadata` | object | no | Freeform edge attributes |

Edge keys follow the same kebab-case constraint as node keys.

## Node References

1. **Local** — a node key (`gateway`) refers to a sibling within the same `nodes` map
2. **Dot-path** — qualified path (`platform.gateway`) traverses containment levels, relative to the edge's owning scope
3. **No absolute paths** — all references are relative to the scope where the edge is defined

Edges may reference both leaf nodes and container nodes.

## Graph Constraints

- All edges are **directed** — `from` is the source, `to` is the target.
- **Cycles** are permitted — system diagrams frequently contain feedback loops.
- **Self-edges** (`from` == `to`) are permitted.
- **Parallel edges** (same `from`/`to`) are permitted with distinct edge keys.

## Common Types

Types are free strings. These are conventions, not constraints:

**Nodes:** `person`, `system`, `service`, `api`, `gateway`, `database`, `queue`, `cache`, `storage`, `worker`, `function`, `group`, `event`, `decision`

**Edges:** `request`, `response`, `query`, `publish`, `subscribe`, `sync`, `async`, `event`, `dependency`, `flow`

## Extension Fields

Fields prefixed with `x-` are extension fields. They are permitted on any object (documents, nodes, edges) and must be preserved by tools during round-trip processing.

```json
{
  "gateway": {
    "title": "API Gateway",
    "type": "gateway",
    "x-cost-center": "platform",
    "x-oncall": "gateway-team"
  }
}
```

Tools must not reject documents containing `x-` fields. Extension fields must not alter the core semantics of the document. Fields not defined by this specification and not prefixed with `x-` should be preserved during round-trip processing but may trigger validation warnings.

## Full Example

```json
{
  "version": "0.3",
  "id": "web-platform",
  "title": "Web Platform Architecture",
  "description": "Web application with API gateway, backend services, and data stores",
  "direction": "TD",
  "nodes": {
    "clients": {
      "title": "Clients",
      "type": "group",
      "nodes": {
        "web": { "title": "Web App", "type": "system" },
        "mobile": { "title": "Mobile App", "type": "system" }
      }
    },
    "backend": {
      "title": "Backend",
      "type": "group",
      "nodes": {
        "gateway": { "title": "API Gateway", "type": "gateway" },
        "auth": { "title": "Auth Service", "type": "service" },
        "users": { "title": "User Service", "type": "service" },
        "orders": { "title": "Order Service", "type": "service" }
      },
      "edges": {
        "gw-auth": { "from": "gateway", "to": "auth", "label": "authenticate", "type": "request" },
        "gw-users": { "from": "gateway", "to": "users", "type": "request" },
        "gw-orders": { "from": "gateway", "to": "orders", "type": "request" }
      }
    },
    "data": {
      "title": "Data Layer",
      "type": "group",
      "nodes": {
        "postgres": { "title": "PostgreSQL", "type": "database" },
        "redis": { "title": "Redis", "type": "cache" },
        "queue": { "title": "Task Queue", "type": "queue" }
      }
    }
  },
  "edges": {
    "web-gw": { "from": "clients.web", "to": "backend.gateway", "type": "request" },
    "mobile-gw": { "from": "clients.mobile", "to": "backend.gateway", "type": "request" },
    "auth-redis": { "from": "backend.auth", "to": "data.redis", "label": "session lookup", "type": "query" },
    "users-pg": { "from": "backend.users", "to": "data.postgres", "type": "query" },
    "orders-pg": { "from": "backend.orders", "to": "data.postgres", "type": "query" },
    "orders-queue": { "from": "backend.orders", "to": "data.queue", "label": "enqueue job", "type": "async" }
  }
}
```

The above Grafo document renders to Mermaid:

```mermaid
flowchart TD
    subgraph clients[Clients]
        clients_web[Web App]
        clients_mobile[Mobile App]
    end
    subgraph backend[Backend]
        backend_gateway{{API Gateway}}
        backend_auth[Auth Service]
        backend_users[User Service]
        backend_orders[Order Service]
        backend_gateway -->|authenticate| backend_auth
        backend_gateway --> backend_users
        backend_gateway --> backend_orders
    end
    subgraph data[Data Layer]
        data_postgres[(PostgreSQL)]
        data_redis[(Redis)]
        data_queue{{Task Queue}}
    end
    clients_web --> backend_gateway
    clients_mobile --> backend_gateway
    backend_auth -->|session lookup| data_redis
    backend_users --> data_postgres
    backend_orders --> data_postgres
    backend_orders -..->|enqueue job| data_queue
```

## Rendering

Grafo is a data format, not a visual format. Renderers are separate tools that translate Grafo documents to visual outputs. Renderers are responsible for mapping nested nodes to subgraphs, resolving `$ref` paths, inferring visual treatment from `type`, and honoring `direction` hints where the target format supports them. The `direction` field is a layout hint — changing it must not alter the semantic meaning of the graph.

Renderers must translate kebab-case keys to target-valid identifiers where necessary (e.g., hyphens → underscores for Mermaid, quoted identifiers for Graphviz DOT).

Edge `label` is optional. When absent, no label is rendered — the edge `type` affects arrow style only, not label text.

### Recommended Shape Defaults

Shape mappings are domain-specific. The defaults below are for **web and software systems** — other domains (network infrastructure, data pipelines, business processes) may define their own mappings. Renderers may override or extend these.

| Node Type | Shape | Rationale |
|-----------|-------|-----------|
| `database` | cylinder | Universal convention |
| `cache` | cylinder | Storage variant |
| `storage` | cylinder | Storage variant |
| `queue` | hexagon | Distinct, suggests buffering |
| `gateway` | hexagon | Network routing component |
| `person` | stadium | Rounded, human-like |
| `event` | rounded | Transient, soft |
| `worker` | rounded | Processing element |
| `function` | rounded | Processing element |
| `decision` | diamond | Universal flowchart convention |
| *(any other)* | rectangle | Safe default |

### Recommended Edge Style Defaults

| Edge Type | Line | Arrow |
|-----------|------|-------|
| `request`, `query`, `flow`, `sync` | solid | filled |
| `response` | solid | open |
| `async`, `publish`, `event` | dashed | filled |
| `subscribe` | dashed | open |
| `dependency` | dotted | filled |
| *(any other)* | solid | filled |
