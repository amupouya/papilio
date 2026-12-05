# Papilio capabilities

This is the proposed capability map for the rebuild. The names identify the
work to design. Supported public imports and dependencies are agreed for each
increment. The base install stays small. Expose a direct API and a ready Dishka
provider alongside each capability that supplies an injectable resource. Both
entry points use the same behavior. Applications decide when and where to use
the capability and supply their own settings, native objects or container.
Examples demonstrate the tools in use. Application structure and business
workflows belong to their callers.

## Capability map

| Capability | What Papilio should make easier |
| --- | --- |
| `db` | Open or reuse relational database resources, use typed statements and results, compose transactions across modules, and run schema and data migrations. |
| `apps` | Declare what a feature app offers and let the entry point select and compose its models, migrations, routes and providers at startup. |
| `fastapi` | Set routing defaults and Dishka integration once. Reuse typed input, query, pagination and response helpers where they save repetition. Keep native router options and per-endpoint overrides. [APIRouter](https://fastapi.tiangolo.com/reference/apirouter/) · [Dishka](https://dishka.readthedocs.io/en/stable/integrations/fastapi.html) |
| `robyn` | Compose native subrouters, attach app resources and optional providers, and integrate request handling and shutdown using Robyn's own lifecycle. Verify per-worker ownership for pooled resources. [Subrouters](https://robyn.tech/documentation/en/example_app/subrouters) · [Dependency injection](https://robyn.tech/documentation/en/api_reference/dependency_injection) |
| `litestar` | Compose native routers and controllers, use native DTO and response contracts, and connect optional Dishka or caller-owned services at the app boundary. [Routing](https://docs.litestar.dev/latest/usage/routing/overview.html) · [Dishka](https://dishka.readthedocs.io/en/stable/integrations/litestar.html) |
| `security` | Offer password hash and verification, token issuance and verification, and authentication helpers over established libraries. Let applications supply credentials, keys and authorization policy. [Argon2](https://argon2-cffi.readthedocs.io/en/stable/howto.html) · [PyJWT](https://pyjwt.readthedocs.io/en/stable/api.html) |
| `settings` | Load explicitly selected sources such as environment variables, dotenv, YAML, JSON, TOML and INI. Let the caller order the sources and add custom loaders. Later sources override earlier ones. Decode once into a dataclass, msgspec Struct or Pydantic model at startup. |
| `types` | Provide reusable value types, aliases and enum contracts. Offer adapter-specific constraints when a modeling library needs them. |
| `inputs` | Offer reusable input shapes and helpers for filtering, sorting, bounded pagination and partial updates. Use the caller's selected model and validation boundary. |
| `outputs` | Offer typed response data for single items, pages, batch results and enum options. Let the caller choose its output model, serializer and response format. |
| `errors` | Supply shared application exceptions and optional native handlers for FastAPI, Robyn and Litestar. Let each app override status mapping and response format. |
| `validators` | Give callers typed functions for reusable value checks and normalization. Keep database lookups and application policies in their own services. |
| `persiantools` | Expose Jalali dates and times, Persian and Arabic digit and character conversion, and localized formatting through the upstream tools. Keep date objects usable in application code. [PersianTools](https://github.com/majiidd/persiantools) |
| `xlsx` | Read and write workbooks, map headers and rows, report row errors, and stream large imports and exports. Evaluate native readers and writers for their actual workload. [openpyxl optimized modes](https://openpyxl.readthedocs.io/en/stable/optimized.html) · [XlsxWriter memory mode](https://xlsxwriter.readthedocs.io/working_with_memory.html) |
| `es` | Manage an Elasticsearch client, search and aggregate with native queries, preserve per-item bulk results, and page with a cursor and consistent snapshot where needed. [Async client](https://www.elastic.co/docs/reference/elasticsearch/clients/python/async) · [Search pagination](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results) |
| `redis` | Manage clients and pools, use configurable cache keys, TTLs and codecs, and preserve native pipeline and transaction behavior. Verify standalone, Sentinel and Cluster independently before advertising them. [Redis async client](https://redis.readthedocs.io/en/stable/examples/asyncio_examples.html) |
| `asyncio` | Offer small helpers for bounded concurrency, deadlines and bridging blocking I/O when applications repeat that code. Keep `uvloop` optional and let the entry point select its loop. Use native `TaskGroup` and timeout behavior. [Python asyncio](https://docs.python.org/3.13/library/asyncio-task.html) · [uvloop](https://github.com/MagicStack/uvloop) |
| `mcp` | Build and run an independent MCP app with tools, resources and prompts. Offer HTTP mounting where the host supports it. Keep native transports, registration and lifecycle with the official SDK. [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) |
| `discovery` | Use a standalone tool to find objects in caller-selected modules or packages and return a typed list. Support instance, subclass and predicate-based matching. Keep registration and resource startup with the caller. [importlib](https://docs.python.org/3.13/library/importlib.html#importlib.import_module) · [pkgutil](https://docs.python.org/3.13/library/pkgutil.html#pkgutil.walk_packages) |
| `tools` | Offer reusable operations for everyday work across application types. Organize helpers by the work they perform, with separate public imports for related operations. [Laravel helpers](https://laravel.com/php/docs/13.x/helpers) |

Additional candidates are `http` for a reusable outbound client and provider
and `testing` for fixtures that exercise completed capabilities. Evaluate each
candidate when a second caller demonstrates repetition.
[HTTPX async client](https://www.python-httpx.org/async/)

### Types, inputs and outputs

- Start with reusable value semantics such as positive integer IDs, page
  bounds, decimal amounts and labeled enums. Let callers choose limits and
  units. Keep plain Python aliases and enums usable on their own. Provide
  Pydantic or msgspec constraints through the corresponding adapter.
  [Python typing](https://docs.python.org/3.13/library/typing.html) · [Pydantic type adapters](https://docs.pydantic.dev/latest/concepts/type_adapter/) · [msgspec supported types](https://msgspec.dev/supported-types)
- Use Pydantic, msgspec and standard dataclasses as first-class model choices.
  Evaluate `TypedDict`, attrs and other shapes where a consumer needs them. Keep
  model construction with the selected type and parse external input with the
  selected validator or decoder. Accept already-compatible objects directly.
  [Python dataclasses](https://docs.python.org/3.13/library/dataclasses.html) · [msgspec API](https://msgspec.dev/api)
- Compare the same partial update with each model choice. Preserve omitted
  fields, explicit null, zero, false and empty values. Use the model's field
  presence features or track supplied keys at the parsing boundary.
  [Pydantic serialization](https://docs.pydantic.dev/latest/concepts/serialization/) · [msgspec unset fields](https://msgspec.dev/supported-types)
- Compare the same page and mixed-success batch across the output choices.
  Keep item types, pagination metadata, and item-level results available to
  the caller. Let HTTP integrations choose the native response and status.

A local PATCH probe preserved missing, null and zero with a Pydantic model, a
msgspec Struct and a dataclass decoded by msgspec. A Pydantic `Field` bound
was enforced by Pydantic. The equivalent msgspec check required native `Meta`
metadata. Verify each supported model path independently.

### Reusable tools

Evaluate helpers for indexing a collection by key with an explicit duplicate
policy, deduplicating in input order, normalizing text, and formatting decimal
values with caller-selected rounding. Add groups as shared use cases emerge.
Keep discovery independently usable and put HTTP, database and async tools
with the capabilities that own those operations. Use standard Python tools
where they already cover the operation.
[Laravel helpers](https://laravel.com/php/docs/13.x/helpers) · [Python itertools](https://docs.python.org/3.13/library/itertools.html)

### First web design decisions

- Start with an existing FastAPI app and two routers. Configure the native
  `DishkaRoute` integration once for the routers that use it. Use the native
  injection decorator where a custom route class or WebSocket requires it.
  Preserve application-owned containers and native router options.
  [Dishka FastAPI integration](https://dishka.readthedocs.io/en/stable/integrations/fastapi.html)
- Evaluate caller-selected defaults such as `201` for create routes in a router.
  An endpoint can override the default with `202` for an accepted operation.
  Set the effective status during route registration so the response and OpenAPI
  agree. Verify both outcomes through the normal entry point.
  [FastAPI status codes](https://fastapi.tiangolo.com/tutorial/response-status-code/)
- Use native request and query models for typed filters, sorting, bounded
  pagination and PATCH presence. Keep validation at the input boundary and let
  repositories choose their actual queries. Keep response classes and envelopes
  selectable. [FastAPI query parameter models](https://fastapi.tiangolo.com/tutorial/query-param-models/)
- Treat the server, loop and response serialization as separate app choices.
  Compare alternatives such as Uvicorn and Granian on the same ASGI workload
  before adding launcher helpers. Preserve the native Robyn runner. Measure
  differences in latency and throughput before promising lower overhead.
  [Uvicorn settings](https://uvicorn.dev/settings/) · [Granian](https://github.com/emmett-framework/granian)

### First discovery design decisions

Use module objects and import paths selected by the application. Start with
scanning the supplied modules. Treat recursive package traversal as an explicit
choice because it can import additional code. Agree predictable ordering,
handling of repeated references, filtering of re-exports and import failures.
Return matched objects to the caller, which can register them or inspect them
before doing so. Apply the same mechanism to providers, routers and other
objects the caller requests. Verify on installed packages with ordinary module
names.
[Python importlib](https://docs.python.org/3.13/library/importlib.html#importlib.import_module) · [Python pkgutil](https://docs.python.org/3.13/library/pkgutil.html#pkgutil.walk_packages)

## Relational database capabilities

The current scope includes relational databases and distributed SQL. Give
every backend a selectable integration and its native operations. Applications
choose the engine, driver, access API, fields and key policy.

| Capability | What the first design should cover |
| --- | --- |
| Connections and pools | Select an engine and driver, open a pool once in the application, use an existing pool when supplied, and release owned resources on shutdown or failure. Keep sync and async capabilities with the driver. |
| Sessions | Give each operation a connection scope independently of HTTP. Let repositories share that session where they share the transaction. Give parallel operations independent sessions. |
| Transactions | Design the context manager and decorator forms of atomic blocks, nested savepoints, rollback-only behavior, autocommit, isolation, read-only options, selection of an outermost boundary and callbacks after commit. Define failures, cancellation and explicit retry where the selected backend supports them. [Django transactions](https://docs.djangoproject.com/en/5.2/topics/db/transactions/) · [Psycopg transactions](https://www.psycopg.org/psycopg3/docs/basic/transactions.html) |
| Statements and repositories | Run bound statements, return typed results, and support single-record, aggregate, paged and streamed reads. Give bulk operations their own entry points and results. Let each repository own its native statements. |
| ORM and schema | Offer common and native field types and options. Let each application choose the key type, generation and constraints per model. Include sequential integers, assigned values, UUIDs, optional bounds and backend-native keys. Create models from several input forms, attach timestamps where needed and update only supplied fields. |
| Migrations | Assemble application-owned metadata or migration declarations, inspect revision state and preview changes when supported. Apply upgrades and data backfills independently of the web app. Verify recovery and rollback on each engine. [Oxyde migrations](https://oxyde.fatalyst.dev/latest/guide/migrations/) · [Tortoise migrations](https://tortoise.github.io/migration.html) |
| Native engine features | Keep engine-specific fields, constraints and operations available in their integration, including PostgreSQL `COPY`, notifications and locking. [PostgreSQL COPY](https://www.postgresql.org/docs/17/sql-copy.html) |

Start with one working path from model fields to a dialect statement and a
session result. Add transaction and repository conveniences, migrations and
optional providers in verified increments. Apply the same workflow to
FastAPI, Robyn and Litestar using each framework's native contracts.

## Independent data capabilities

Document stores, key-value and wide-column stores, graph, analytics and
time series, and search and vector retrieval are five separate capability
areas alongside relational `db`. Develop them when needed with tools suited
to each workload. Graph belongs under `papilio.graph`.
