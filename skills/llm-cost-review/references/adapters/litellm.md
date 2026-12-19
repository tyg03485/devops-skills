# Gateway configuration levers: LiteLLM mapping

> **Adapter: concrete examples, not recommendations.** Written 2026-12.
> Product names, configuration keys, syntax and lifecycle status in this file
> go out of date. Before using anything here, check it against the current
> documentation for the version in use; where they differ, the documentation
> wins. The skill's method does not depend on this file; it only saves lookup
> time for the products named.

Concepts are gateway-agnostic; key names are given for LiteLLM (verified
against its router configuration docs, December 2026) because it is common.
Check names against the docs for the version in use before proposing a diff,
and mark anything unverified "to confirm". For other gateways (Portkey,
Envoy AI Gateway, Kong AI Gateway, in-house routers), map the concept to
their equivalent and cite their docs.

LiteLLM proxy config layout: `model_list` (deployments, each with
`model_name` = the group callers use, `litellm_params`, `model_info`),
`router_settings`, `litellm_settings`, `general_settings`. Keys, teams and
users are managed through the admin API.

## 1. Model groups and aliases
- One group per workload class (or per quality tier) so routing can change
  without callers changing. `model_group_alias` maps old names to groups.
- Several deployments per group (providers, regions, accounts) for capacity
  and availability.
- Purpose: decouple callers from vendors; make model swaps a config change.

## 2. Routing strategy (`router_settings.routing_strategy`)
| Value | Use when |
|---|---|
| `simple-shuffle` (default) | deployments are equivalent; use `weight` (and `rpm`/`tpm`) on deployments to split traffic, e.g. canary 5% |
| `least-busy` | latency-sensitive, uneven request durations |
| `latency-based-routing` | pick the fastest deployment recently; tune with `routing_strategy_args` (`ttl`, `lowest_latency_buffer`) |
| `usage-based-routing-v2` | stay under per-deployment rpm/tpm limits (rate-limit-bound tiers) |
| `cost-based-routing` | equivalent-quality deployments with different prices |

Deployment params: `weight`, `order` (lower tried first; failover to higher),
`rpm`, `tpm`, `max_parallel_requests`. Use `order` for "cheap provider first,
premium only on failure"; use `weight` for canaries.

Routing groups and complexity/auto routing exist in recent versions
(`routing_groups`, an auto-router / `complexity_router_config`): to confirm
for your version before proposing.

## 3. Fallbacks
- `fallbacks`: group -> list of groups on error. Point to equal-quality
  alternatives on another provider, not to a pricier tier by default.
- `context_window_fallbacks`: send oversized inputs to a long-context group
  instead of failing (and retrying).
- `content_policy_fallbacks`: for provider policy refusals.
- `max_fallbacks` (default 5): cap hops so one request can't fan out.
- `enable_pre_call_checks: true`: filter deployments by context window (and
  region) before calling, avoiding a failed call plus fallback.
- Measure: fallback rate per group; a daily fallback means the primary is
  under-provisioned or misconfigured.

## 4. Retries and cooldowns
- `num_retries` (default 2): total retries; multiplies cost during incidents.
- `retry_policy` / `model_group_retry_policy`: retries per error type (retry
  rate limits and timeouts, don't retry bad requests or auth errors).
- `retry_after`: minimum backoff seconds.
- `allowed_fails` (default 3) and `allowed_fails_policy`: failures before a
  deployment is cooled down; `cooldown_time` (default 5 s) how long.
  Cooldowns that flap point to a limit set too low or a bad deployment.
- Purpose: keep transient errors cheap and stop hammering a failing provider.

## 5. Timeouts
- `timeout`, `stream_timeout` (router) and per-deployment values: align
  client < ingress < gateway < upstream deliberately. A gateway timeout shorter
  than generation time bills tokens and returns nothing.

## 6. Caching
- Response cache: `litellm_settings.cache: true` with `cache_params` (Redis,
  and semantic variants backed by an embedding model; types to confirm for
  your version). `router_settings.cache_responses`, `caching_groups` to scope
  it. Only for deterministic or reusable outputs; set TTLs; never cache
  per-user private answers across users.
- Provider prompt/prefix caching: pass through provider cache controls and
  restructure prompts so the static part comes first. Usually the biggest
  saving for long system prompts, RAG templates and agent tool schemas.

## 7. Budgets, rate limits and attribution
- Per key/team/user: `max_budget` + `budget_duration`, `tpm_limit`,
  `rpm_limit`, `max_parallel_requests`, `model_rpm_limit`, `model_tpm_limit`
  (admin API; per-model budgets are an enterprise feature).
- Proxy-wide: `litellm_settings.max_budget`.
- Per provider: `router_settings.provider_budget_config` to cap spend on a
  provider and route elsewhere when exceeded.
- Tags: request tags plus `enable_tag_filtering` route by tag and attribute
  spend; require team/route tags so every dollar has an owner.
- Alerts on spend rate and budget thresholds per team.

## 8. Rollout of config changes
1. Hygiene (budgets, retry caps, timeouts, pre-call checks, tags): low risk.
2. Caching: measure hit rate in staging, then enable per group.
3. Model or routing changes: offline eval -> `weight` canary (for example 5%)
   with quality, latency, error and cost metrics -> ramp -> remove old.
4. Every change has a rollback (previous config version) and an owner.
