# Where LLM spend data lives

Exact tables, fields and endpoints differ by product and version. Identify
the products and versions in use, then discover the schema (list tables and
columns, read the product's docs) before querying.

## LLM gateway
- Gateways that enforce budgets (e.g. LiteLLM with its Postgres spend logs)
  usually keep a per-request spend log in their database: model, key, team/user, tokens, cost, timestamps, status. Query a
  read replica or ask for an export; aggregate to hourly by model, key and
  team if volumes are large.
- Many gateways also export metrics for spend, tokens and requests by model,
  key and team. Good for trends; usually not enough for repeat detection.
- Gateway logs mark retries and failovers; join them in if the spend log
  doesn't.

## LLM observability / tracing tool
- Tools such as Langfuse, Phoenix or Helicone store usage and cost per
  generation and can export by project, model and
  time. Its cost comes from its own price table: reconcile with billing.
- It also holds prompts and outputs: export usage fields only.

## Provider billing
- Hosted model providers and cloud model platforms offer usage and cost
  exports, often into the cloud's billing export or data warehouse. This is
  the number finance sees; reconcile the gateway total against it and explain
  the gap (cached tokens, discounts, taxes, free tiers, direct calls that
  bypass the gateway).

## Self-hosted models
- Cost is infrastructure, not tokens: accelerator node hours x price divided
  by tokens served. Pull accelerator utilisation and tokens per second from
  the serving engine's metrics; idle accelerators are the main waste.

## Data hygiene
- Discover the field names the instrumentation actually uses (GenAI
  semantic-convention names change between versions).
- Use one source per question; traces and provider billing both count
  tokens, so adding them double-counts.
- Label any cost computed from tokens x a price file as an estimate, and say
  which price file and date.
- Keep finish reason (length limit, content filter) and reasoning/thinking
  token counts where available: truncation and retries burn tokens without
  producing outcomes.

## Columns to ask for
time, team/project, key/user (or a pseudonymous ID), model, provider or
deployment, route/use case if tagged, input tokens, output tokens, cached
input tokens, cost, status, latency (time to first token and total),
retry/failover marker, finish reason, reasoning tokens, outcome marker
(task resolved or not) if the application records one, prompt-prefix hash. No prompt or completion text.
