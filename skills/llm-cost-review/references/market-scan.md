# Scanning the model market (every run)

The model landscape changes too fast for any list in this repo to stay
right, so this file holds the method and the sources, never model names or
prices. Each run builds a dated snapshot.

## Sources, in order of authority

1. **Provider pricing and model pages** for each provider in scope (hosted
   frontier labs, cloud model platforms, and open-weight hosting providers if
   allowed). Authority for price, context window, regions and status.
2. **Provider deprecation / lifecycle pages**: retirement dates for models
   currently in use. A model being retired is a forced migration; plan it.
3. **Provider docs for cost features**: prompt/prefix caching (price of
   cached reads and writes, minimum prefix, TTL), batch APIs (discount,
   turnaround), priority or provisioned throughput, rate-limit tiers.
4. **Independent comparisons** of quality, speed and price across providers
   (benchmark aggregators and public leaderboards). Good for shortlisting;
   check the date and the benchmark's relevance to the class.
5. **Usage-trend sources** (for example public model-usage rankings of
   multi-provider routers) for what others are moving to. A signal, not proof.
6. **The gateway's built-in price table**, if it has one. Convenient, but it
   can lag; if it disagrees with the provider page, the provider page wins,
   and the gateway's cost numbers in spend logs are wrong by the same amount.

Use web search to find the current URLs; don't rely on remembered URLs or
remembered numbers. Record the date each page was read.

## What to capture per candidate model

| Field | Notes |
|---|---|
| Provider / platform, model ID | the exact ID the gateway will call |
| Price per 1M input, output, cached input tokens | plus cache-write price if separate; batch price if offered |
| Context window, max output | |
| Latency class | TTFT and throughput from an independent source or your own test |
| Capabilities | tool use, structured output / JSON schema, vision, reasoning modes |
| Regions / data residency | which regions, data retention and training terms |
| Status | GA / preview / deprecated (retirement date) |
| Source and date | URL and date read for each fact |

## Snapshot file (private): `llm-landscape.md`

```
# LLM landscape snapshot - built <YYYY-MM-DD> by llm-cost-review
Scope: providers <...>; constraints <residency, allowed providers>
Expires: <date + 30 days> or on any provider price/model announcement

## Candidates
| Provider | Model ID | $/1M in | $/1M out | $/1M cached | Context | Latency | Tools/JSON | Regions | Status | Source (date) |

## Changes since previous snapshot
- <new models, price changes, deprecations that affect current routing>

## Shortlist per workload class
| Class | Candidates (best first) | Why | Eval status |
```

Keep the previous snapshot; the diff between snapshots is often the most
useful output of a monthly run ("price of X dropped 50%", "Y retires in 60
days, 18% of our traffic").

## Guardrails

- A model is recommendable only if every field used in the decision has a
  dated source. Otherwise label it "unverified" and leave it out.
- Benchmarks rank general ability; your eval on your traffic decides.
- Note lock-in and availability: single-provider routing for a critical
  class needs a fallback outside that provider.
