# Gateway levers: goals, signals, proposals

Every LLM gateway (e.g. LiteLLM, Portkey, Envoy AI Gateway, Kong AI Gateway,
an in-house router) exposes some version of these levers under its own names.
This file describes what each lever is for, the signal that says it needs
tuning, and what a proposal must contain. To turn a proposal into a config
diff, read the gateway's current configuration reference for the deployed
version and map each lever to its actual keys; cite the doc and version.
A dated mapping for one gateway is in `adapters/` as a shortcut, to verify
before use.

## 1. Stable model names for callers
- Goal: callers ask for a capability ("fast-extract", "assistant-default"),
  not a vendor model, so routing changes don't need caller changes.
- Signal: callers hard-code provider model IDs; a model swap needs many PRs.
- Proposal: one named group per workload class, each with one or more
  deployments; aliases for legacy names during migration.

## 2. Choosing among deployments in a group
- Goal: spread load across equivalent deployments for capacity, latency or
  price; prefer cheaper ones, keep premium for failure or overflow.
- Signals: one deployment saturating while others idle; rate-limit errors
  on one account; latency differences between regions or providers.
- Proposal: the selection policy per group (even spread, weighted, least
  busy, lowest latency, lowest cost, stay-under-limits, priority order; for
  example LiteLLM names these simple-shuffle, least-busy,
  latency-based-routing, cost-based-routing, usage-based-routing), with
  weights or priorities. Use weights for canaries of new models.

## 3. Failover
- Goal: an error on one deployment or provider is absorbed without a pricier
  silent fallback or a request fan-out.
- Signals: fallback events daily (primary under-provisioned or broken);
  fallbacks landing on more expensive models; oversize inputs failing then
  retried.
- Proposal: per-group fallback chains to equal-quality alternatives on other
  providers or regions; a separate path for inputs that exceed context
  limits; a cap on hops; pre-call checks that filter unsuitable deployments
  before the call.

## 4. Retries and back-off
- Goal: retry only what can succeed on retry, cheaply.
- Signals: spend and request volume rising with error rate; retries on
  client errors (bad request, auth); synchronized retry spikes.
- Proposal: retries per error class (yes for rate limits and transient
  server errors or timeouts, no for client errors), minimum back-off, total
  attempt budget per request.

## 5. Taking unhealthy deployments out of rotation
- Goal: stop sending traffic to a failing deployment quickly, bring it back
  safely.
- Signals: repeated errors to one deployment; health flapping in and out.
- Proposal: failure threshold and cool-down period per group, tuned from
  observed error bursts; alerting when a deployment is out.

## 6. Timeouts
- Goal: no layer gives up before the work can finish, and no request hangs
  forever.
- Signals: gateway timeouts below p99 generation time (tokens billed, no
  answer); client timeouts shorter than gateway timeouts (gateway keeps
  working for a caller that left).
- Proposal: explicit request and stream timeouts per group, ordered from
  client to upstream, documented next to ingress and client settings.

## 7. Caching
- Goal: never pay twice for the same work where reuse is acceptable.
- Signals: repeated prompt hashes; long identical prompt prefixes; low cache
  hit rate where a cache exists.
- Proposal: provider-side prefix caching for long static prompt parts
  (restructure prompts: static first, variable last); exact-match response
  cache for deterministic, shareable outputs with a TTL; similarity-based
  cache only where near-duplicate answers are acceptable and evaluated. Never
  share cached answers across users when the answer is private.

## 8. Budgets, rate limits and attribution
- Goal: every dollar has an owner, and no owner can overspend by accident.
- Signals: spend not attributable to a team; no budgets; runaway keys;
  one provider's spend over its commitment.
- Proposal: per team/key budgets with reset periods and alert thresholds;
  request and token rate limits; concurrency caps; per-provider spend caps
  that shift traffic elsewhere when reached; mandatory team/route tags.

## 9. Complexity-based routing
- Goal: send easy requests to cheap models and hard ones to strong models.
- Signals: a class with highly variable difficulty, mostly served by a
  strong model.
- Proposal: a cascade (cheap first, escalate on low confidence or failed
  validation) or a routing classifier, introduced behind an evaluation and a
  canary. Check whether the gateway supports this natively in the deployed
  version or whether it belongs in the application.

## 10. Rolling out config changes
1. Hygiene first (attribution, budgets, retry caps, timeouts, pre-call
   checks): low risk, no quality evaluation needed.
2. Caching: measure hit rate in staging, then enable per group.
3. Model and routing changes: offline evaluation on real samples, weighted
   canary with quality, latency, error and cost metrics, ramp, then retire the
   old route.
4. Every change is versioned, has an owner and a rollback.
