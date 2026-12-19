# AI infrastructure components and where errors come from

Component names are examples; map yours in the private investigation file.

## Typical request path

```
client / app / agent
  -> ingress, API gateway, auth proxy        (authn, WAF, rate limit)
  -> LLM gateway / proxy                     (virtual keys, budgets, routing,
     e.g. LiteLLM, Portkey, Envoy AI GW,      fallbacks, retries, caching)
     Kong AI, an in-house router
       -> hosted model APIs                  (OpenAI, Anthropic, Gemini/Vertex,
                                              Bedrock, Azure OpenAI, ...)
       -> self-hosted serving                (vLLM, SGLang, TGI, Ollama,
                                              Triton, KServe, Ray Serve)
side paths
  gateway -> Postgres (keys, spend, config), Redis (rate limits, cache, router state)
  gateway -> observability SDK/callback -> LLM tracing (Langfuse, Phoenix,
             Helicone, OTel collector) -> its own DB/queue/object store
  app -> vector store (pgvector, Qdrant, Weaviate, Milvus, ...)
```

## Who produced this error?

| What the client sees | Usually produced by | Tell-tale signs |
|---|---|---|
| 401/403 before any model call | ingress/auth proxy or gateway key check | gateway log says invalid/expired key; no upstream call logged |
| 400 "budget exceeded" / "rate limit" with gateway's own wording | gateway budgets or rate limits | message names the key/team/user; upstream not called |
| 429 with provider's body (TPM/RPM, "overloaded", quota) | upstream provider | gateway logs show upstream status 429 and provider request ID |
| 400 context length / invalid request | upstream or gateway validation | prompt size near the model's limit; specific model only |
| 404 model not found | gateway model alias / routing config | recent config change; only one alias affected |
| 500 from gateway with stack trace | gateway itself (DB, Redis, callback, bug) | errors also on health/admin endpoints; DB/Redis errors in logs |
| 502/503/504 at ingress | gateway pods down, not ready, or slower than ingress timeout | pod restarts/readiness failures; ingress timeout < gateway timeout |
| stream cut mid-response | idle timeouts on LB/ingress/proxy, pod termination, upstream reset | cut at a fixed duration; deploy or scale-in at the same time |
| request succeeded but no trace | observability pipeline | gateway fine; tracing ingest queue, worker or DB lagging |
| 5xx from self-hosted server | serving engine | OOM, KV cache full, model load, NCCL/GPU errors |

## Things that change behaviour silently

- Retries and fallbacks in the gateway: one client request can become several
  upstream calls, to other models. Error rates and spend move together.
- Cooldowns: a deployment marked unhealthy is skipped for a while, shifting
  load to the rest.
- Caching layers: cache hits skip the provider and hide upstream problems.
- Timeouts at each layer: the shortest one wins and decides who logs the error.
