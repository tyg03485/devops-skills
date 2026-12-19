---
name: ai-infra-investigate
description: Find the root cause of a live or recent problem in AI infrastructure, strictly read-only with the user's local credentials - LLM gateways and proxies (e.g. LiteLLM, Portkey, Envoy AI Gateway), model serving engines (e.g. vLLM, SGLang, KServe), LLM observability (e.g. Langfuse, OpenTelemetry), and the databases, caches and queues behind them, on Kubernetes or a cloud. Correlates alerts, metrics, logs, traces and cluster state (e.g. Prometheus or VictoriaMetrics, VictoriaLogs, Loki, cloud logging) against explicit hypotheses. Use whenever the user says things like "why is the gateway throwing 429s/5xx", "latency regressed after the deploy", "model server alert firing", "traces are missing", "pods keep getting OOMKilled", or a sudden spend spike tied to errors, retries or a loop. For recurring or structural spend reviews use llm-cost-review; to write up a resolved incident use postmortem-write. Never changes anything.
license: Apache-2.0
metadata:
  version: "0.1.0"
---

# Investigate an AI infrastructure problem (read-only)

Discover before you query. Hypothesise before you correlate. Confirm with
two independent signals before you conclude.

## 0. Safety preflight (always first)

You only read. You never restart, scale, delete, patch, exec into pods,
port-forward, change config, rotate keys or run `apply`. If the fix needs
any of that, you write it down for a human.

1. Load the private environment file if it exists:
   `.agents/investigation.md` in the current repo or a parent, else
   `${DEVOPS_SKILLS_CONFIG:-~/.config/devops-skills}/investigation.md`.
   It names environments, kube contexts, metric/log endpoints, how to
   authenticate to them, service names and known quirks. Use only the
   endpoints and contexts it lists unless the user names another.
2. Check what your credentials can do and tell the user:
   - `kubectl config current-context` and `kubectl auth can-i --list` (or
     `kubectl auth can-i delete pods -n <ns>`; you want "no").
   - For cloud CLIs, the active account/role (`gcloud config list`,
     `aws sts get-caller-identity`, `az account show`).
   If the credentials can write, say so once and continue with read-only
   commands only. Suggest a viewer context for next time.
3. In Claude Code, if the **readonly-guard** skill is installed, invoke it
   now so mutating shell commands are blocked for this session.

Never print secrets: don't `kubectl get secret -o yaml`, don't echo API keys
or env vars that hold them, redact tokens from any output you quote.

## 1. Scope the problem

Get or infer, in one short block:

- **Symptom** in the user's words, and as a measurable signal (error rate,
  status code, latency percentile, missing data).
- **Start time** (and end, if over), with time zone. Convert everything to UTC
  for queries.
- **Blast radius**: which models, routes, tenants/keys, regions, pods.
- **What changed** near the start: deploys (`kubectl rollout history`,
  ReplicaSet ages, image tags), config changes, provider status pages, traffic
  shifts, quota changes.
- **Live or over?** If users are still affected, say early which mitigation
  a human could take while you keep looking (roll back the last change, fail
  over to another provider or region, shed a noisy tenant), with the evidence
  for it. Root cause can follow.

## 1b. Read what monitoring already knows

Before writing queries: firing and pending alerts, active silences and
inhibitions, SLO burn rates, and whether alert rules themselves are erroring
(a broken rule is a blind spot). Read only; never create or change silences.
If the alert source can't be reached, report alert state as **unverified**,
not as "no alerts".

## 2. Map the request path

Write the path for the failing request, hop by hop, using
`references/components.md`:

`client -> ingress/auth -> LLM gateway -> (provider API | self-hosted server)`
with side paths to the gateway's DB/cache, the observability pipeline and
any vector store.

Decide which hop emits the error first. Status codes and error bodies usually
say which layer produced them; `references/components.md` has the
classification table.

## 3. Discover the signals that actually exist

Empty query results are not evidence of health; they are usually a wrong
metric name, label or time range.

- Metrics: list metric names by prefix before querying (for example
  `/api/v1/label/__name__/values` with a `match[]` on the component's job or
  prefix). Confirm label names (`/api/v1/labels`, `/api/v1/series`).
- Logs: find the stream/label that selects the component, then sample a few
  lines in the window before filtering.
- Cluster: `kubectl get pods,events -n <ns> --sort-by=.lastTimestamp` around
  the start time.
- Check the target really exists in the data (the namespace, service or
  model appears in label values or log fields) before concluding anything
  from its absence; read metric metadata for the type (a counter needs a rate,
  a gauge doesn't).
- Keep queries cheap: always an explicit time window, the most selective
  stream or label filter first, only the fields you need, instant queries
  before range queries. A heavy query against a struggling observability
  backend can make the incident worse.
- End discovery with a **coverage line**: which backends have data for this
  target and window, and which don't.

If the harness supports parallel workers, discovery per backend can run in
parallel; workers return raw findings and a status (complete, partial,
failed), and only you form hypotheses.

How to read each signal type is in `references/signals.md`; dated query
syntax for some common backends is in `references/adapters/`, to verify
against the deployed version before use.

## 4. Form hypotheses, at most three at a time

For each, write what it predicts in **two different signal types**, for
example:

> H1: upstream provider rate-limited us. Predicts: gateway logs show 429 with
> the provider's error body; gateway metrics show upstream 429s by model
> rising at T; our request rate did not jump (else H2).

Use `references/playbooks.md` for the common failure patterns and the
signals that separate them, and the signal hierarchy in
`references/signals.md` when signals disagree (logs explain, they don't
decide).

## 5. Test them

- Test one hypothesis at a time, starting with the most likely.
- Query the smallest window that covers the onset plus a baseline (the same
  window one day or one week earlier).
- When only part of the traffic fails, compare the failure rate per
  attribute (model, deployment, key or team, version, pod, region) against the
  overall rate; an attribute with roughly double the rate that also covers
  most failures is a strong lead.
- Align timelines: metric step change, first error log line, pod events,
  deploy time. Causes come before effects.
- Prefer rates and percentiles over averages (averages hide throttling and
  tail latency). Restart counts tell you "it restarted", not why.
- A hypothesis is **confirmed** when two independent signal types agree and
  the timing fits; **ruled out** when a prediction clearly fails; otherwise
  it stays open.
- Stop when one hypothesis is confirmed and the others are ruled out, or when
  further queries can't change the conclusion. Say which.
- After three hypotheses fail, stop adding queries and re-scope: wrong
  window, wrong namespace or service, a data source not yet consulted, or a
  question for the user.

**Confidence.** Start at high. Drop to medium when a corroborating signal is
missing or two failure modes both fit; drop to low when only one signal type
supports it or signals conflict. Never claim high when the cause depends on
application behaviour and the application's logs weren't available. Don't
manufacture doubt either: state unambiguous findings plainly.

**Valid outcomes include** "no incident: the alert fired but the system is
healthy" (say why the alert fired), and, when the user supplied evidence but
you have no access, a conclusion from that evidence plus the exact query that
would settle it.

**Red flags in your own reasoning:**

| Thought | Why it's wrong |
|---|---|
| "The query returned nothing, so it's fine" | Usually a wrong name, label or window; discovery first |
| "I know this metric's name" | Names differ by product and version; list them |
| "One signal is enough" | Root cause needs two independent signal types |
| "I'll correlate later" | Align the timeline as you go; causes precede effects |
| "The average looks normal" | Averages hide tails and throttling |
| "It restarted, so it's a memory leak" | One kill isn't a leak; look at the curve and the reason |

## 6. Report

```
Summary: <one sentence: what broke, why, is it still happening>
Impact: <who/what, how much, from-to (UTC and local)>
Root cause: <statement> (confidence: high | medium | low, and why)
Evidence:
  - [metrics] <query> -> <result>
  - [logs] <query> -> <key lines, secrets redacted>
  - [k8s] <command> -> <finding>
Ruled out: <hypothesis> - <the signal that ruled it out>
Timeline (UTC): <HH:MM event> ...
Suggested actions (for a human to run): <fix, mitigation, follow-up>
Coverage: <backends with data / without>
Gaps: <signals that were missing or inaccessible>
```

For a live incident handed to someone else, add: what was tried, the
current working theory, the next checks, and who owns the mitigation.

Keep it short; the user can ask for the raw output. Don't hedge a finding the
evidence clearly supports, and don't upgrade one it doesn't.
