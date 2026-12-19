# AI infrastructure components and where errors come from

Map the real products and versions in the private investigation file; this
file uses roles, not product names.

## Typical request path

```
client / application / agent
  -> edge: ingress, API gateway, auth proxy     (authentication, WAF, edge rate limits)
  -> LLM gateway / proxy                         (virtual keys, budgets, routing,
     e.g. LiteLLM, Portkey, Envoy AI Gateway      failover, retries, caching)
       -> hosted model APIs                      (external providers, cloud model platforms)
       -> self-hosted serving engine             (model servers on accelerators,
          e.g. vLLM, SGLang, TGI, Triton)
side paths
  gateway -> its database (keys, spend, config) and cache (rate-limit counters,
             response cache, routing state)
  gateway -> tracing / observability pipeline -> its own store, queue, object storage
             (e.g. Langfuse, Phoenix, an OpenTelemetry collector)
  application -> retrieval store (vector index, search)
```

## Who produced this error?

| What the client sees | Usually produced by | Tell-tale signs |
|---|---|---|
| 401/403 before any model call | edge auth or gateway key check | gateway log says invalid/expired key; no upstream call logged |
| "budget exceeded" / "rate limit" in the gateway's own wording | gateway budgets or limits | message names a key/team/user; upstream not called |
| 429 with the provider's error body | upstream provider limits or capacity | upstream status and provider request ID in gateway logs |
| 400 context length / invalid request | upstream or gateway validation | input size near the model's limit; one model only |
| 404 model not found | gateway model naming or routing config | recent config change; one name affected |
| 500 from the gateway with a stack trace | gateway itself or its database/cache/callbacks | errors on admin or health endpoints too; dependency errors in logs |
| 502/503/504 at the edge | gateway pods down, unready, or slower than the edge timeout | restarts, readiness failures; edge timeout shorter than gateway timeout |
| stream cut mid-response | idle timeouts on a proxy or load balancer, pod termination, upstream reset | cut at a fixed duration; rollout or scale-in at the same time |
| request succeeded but no trace | observability pipeline | gateway healthy; tracing ingest queue, worker or store lagging |
| 5xx from a self-hosted model server | serving engine | out of memory, cache full, model load, accelerator errors |

## Things that change behaviour silently

- Retries and failover inside the gateway: one client request can become
  several upstream calls, to other models. Errors and spend move together.
- Cool-downs: a deployment marked unhealthy is skipped for a while, shifting
  load to the rest.
- Caches: hits skip the provider and hide upstream problems.
- Timeouts at each layer: the shortest decides who logs the error.
