---
name: llm-cost-review
description: Optimise LLM cost and reliability end to end for an LLM gateway or proxy (e.g. LiteLLM, Portkey, Envoy AI Gateway, Kong AI) - profile current usage into workload classes, scan the CURRENT model and pricing landscape across providers and open-weight hosts (dated, refreshed each run, never from memory), pick the best model scenario per workload class, and turn it into concrete gateway configuration changes (deployment selection, stable model names, failover chains, retries and cool-downs, timeouts, caching, budgets and rate limits) mapped to the deployed gateway's own config keys, with savings estimates and an evaluation and rollout plan. Use for "why did LLM spend go up", "how do we cut LLM cost", "which models should we route to now", monthly cost reviews, or tuning gateway config. For root-causing errors, outages or a sudden spike tied to an incident, use ai-infra-investigate. Reads data and config only; never changes the gateway.
license: Apache-2.0
metadata:
  version: "0.3.0"
---

# LLM cost and routing review

Target task: decide **what the gateway should route where, and how it should
be configured**, given how the organisation uses LLMs today and what the
model market offers today. The answer is not fixed: models, prices and
provider capabilities change monthly, so every run rebuilds the market view
and dates it.

The output is a report plus a **proposed gateway config diff**. You never
apply config, change keys, budgets or routing. You propose; humans roll out.

## 0. Frame the run

One line each: period (and comparison period for a spike), scope (which
gateway or accounts), goal (explain a change, cut cost by X, keep p95
latency under Y, improve availability), hard constraints (allowed providers,
data residency, contracts or committed spend, models that must not change).
Ask only for what you can't find. Constraints come from the user or the
private investigation file (`.agents/investigation.md` or
`${DEVOPS_SKILLS_CONFIG:-~/.config/devops-skills}/investigation.md`).

## 1. Profile current usage

1. Get spend and usage data read-only (`references/data-sources.md`): per
   request or hourly aggregates with time, team, key, route/tag, model,
   deployment, input/output/cached tokens, cost, status, latency (TTFT and
   total), retry/fallback marker. Never pull prompt or completion text.
2. Break it down from this skill's folder:
   `python3 scripts/cost_breakdown.py spend.csv --cost <col> --group model --group <team col> --group <route col> --time <col> --status <col> --in <col> --out <col> [--cached <col>] [--hash <col>]`
   For a spike, decompose the change into volume, mix and size.
3. Group traffic into **workload classes** with
   `references/workload-classes.md`: by task, token shape, latency need,
   quality bar, context length, tool use and data constraints. Each class
   gets its share of cost and volume. This is the unit the rest of the run
   optimises.
4. Compute **unit cost per successful outcome** for each class (per
   resolved task, answered question or processed document, including retries,
   failed calls and failovers). Per-token prices mislead: a cheaper model that
   needs more retries or longer prompts can cost more per outcome.
5. Quantify waste with `references/waste-patterns.md` (retries, failed
   calls, repeats, oversized models, bloated prompts, loops, idle keys).

## 2. Read the current gateway configuration

Read, don't change: the gateway config in its repo, or read-only admin
endpoints if the user provides a read-capable key. Identify the gateway and
its deployed version, and read that version's configuration reference.
Record:
model groups and their deployments, routing strategy, retries and retry
policy, cooldown and allowed fails, timeouts, fallbacks, caching, budgets and
rate limits on keys/teams, tag routing. Compare what is configured with what
the data shows actually happens (for example fallbacks firing daily, cooldowns
flapping, timeouts shorter than p99).

## 3. Scan the market now

Follow `references/market-scan.md`. In short:

- Read the **current** pricing and model pages of the providers in scope
  (and of open-weight hosts if allowed), deprecation schedules, batch and
  prompt-caching terms, rate-limit tiers, regions.
- Read at least one independent comparison of quality, speed and price, and
  one usage-trend source, and say how old each is.
- For every candidate model record: price per million input / output /
  cached tokens, context window, latency class, tool use and structured
  output support, regions/residency, status (GA, preview, deprecated with
  date), and the date and URL you read it from.
- Save the result as a dated snapshot in the private config folder
  (`llm-landscape.md`, template in `references/market-scan.md`). Reuse a
  snapshot only if it is younger than 30 days and the user agrees; otherwise
  rebuild it.

Never fill prices, model names or capabilities from memory. If a page can't
be read, mark that model "unverified" and keep it out of the recommendation.

## 4. Choose a scenario per workload class

For each class, propose the cheapest configuration that meets its quality,
latency and constraint bar:

- **Primary** model or tier, and why it fits this class.
- **Fallback chain** for availability: another provider or region at
  similar quality, never a silently more expensive model; context-window
  fallback for oversize inputs.
- **Cascade or auto-routing** where requests vary in difficulty: a small model
  first, escalate on low confidence or on a complexity rule.
- **Caching**: provider prompt/prefix caching for long static prefixes,
  response cache for exact repeats, semantic cache only where near-duplicate
  answers are acceptable.
- **Batch** for offline work where the provider offers batch pricing.
- **Self-hosted open-weight** only when volume, data constraints or latency
  justify the fixed accelerator cost; show the break-even volume.
- **Commitments** (provisioned throughput, reserved capacity, committed-use
  or enterprise agreements) only for the stable baseline: use a lookback of
  about two months, compute break-even utilisation, and state the term risk
  if models or prices change during the term.

Every model change carries an **evaluation plan**: a sample of real traffic
for that class, task-specific pass criteria, offline comparison, then shadow
or canary with metrics and a rollback trigger.

## 5. Translate into gateway configuration

Use `references/gateway-levers.md` for what each lever is for and what a
proposal must contain, then map each lever to the deployed gateway's actual
configuration keys from its current docs (a dated mapping for one common
gateway is in `references/adapters/`, to verify before use). Produce a
**proposed diff** against the current config, grouped by change, each with
its purpose. Typical items:

- stable model names per workload class (and aliases so callers don't change);
- deployment selection policy and weights or priorities per group;
- failover chains, oversize-input path, hop cap;
- retries per error class, back-off, failure threshold and cool-down;
- timeouts and stream timeouts aligned with ingress and client timeouts;
- caching settings and which groups use them;
- budgets and rate limits per team/key, provider budgets, alerting thresholds;
- tags for attribution where spend isn't attributable today.

Mark keys you couldn't verify for the gateway version in use as "to confirm".

## 6. Prioritise and govern

Score each proposal by monthly saving x confidence / effort, with a risk
column; hygiene with no quality risk goes first. Propose the governance that
keeps savings: per-team showback, budget alerts on actual and forecast spend,
spend-anomaly alerts per key and model, and a monthly re-run of this review.

## 7. Report

```
Run date: <date>   Period: <from-to> (vs <prior>)   Total: $X (Δ +Y%)
Driver: volume | mix | size, mainly <class/team/model>

Workload classes
| Class | Share of cost | Volume | Current model(s) | Proposed scenario | Est. saving/month |

Waste found
1. <pattern> - <evidence> - ~$N/month

Gateway config changes (proposed diff attached)
1. <change> - purpose - expected effect - risk

Rollout
1. hygiene first (no eval needed) -> 2. caching -> 3. model changes behind canary

Market snapshot: <file>, built <date>; sources: <list with dates>
Data gaps / unverified: <...>
```

Show the arithmetic for each saving. Keep team and person names inside the
audience that asked; per-team spend can be sensitive. Suggest when to re-run
(monthly, or when a provider changes prices or ships a model in a class you
use).
