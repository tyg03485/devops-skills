---
name: ai-infra-investigate
description: Find the root cause of a problem in AI infrastructure - LLM gateways and proxies (LiteLLM, Portkey, Envoy AI Gateway, Kong AI), model serving (vLLM, SGLang, TGI, Ollama, KServe, Triton), LLM observability (Langfuse, Arize Phoenix, Helicone, OpenTelemetry GenAI), their databases, caches and queues, on Kubernetes or a cloud - strictly read-only, using the user's local credentials. Correlates metrics, logs, traces and cluster state (VictoriaMetrics/Prometheus, VictoriaLogs/Loki/Elasticsearch/cloud logging, kubectl) against explicit hypotheses. Use for errors (429, 5xx, timeouts), latency, fallback or routing problems, missing traces, OOMs, GPU or KV-cache pressure, and cost spikes. Never changes anything.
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

Query syntax for each backend is in `references/signal-adapters.md`.

## 4. Form at most three hypotheses

For each, write what it predicts in **two different signal types**, for
example:

> H1: upstream provider rate-limited us. Predicts: gateway logs show 429 with
> the provider's error body; gateway metrics show upstream 429s by model
> rising at T; our request rate did not jump (else H2).

Use `references/playbooks.md` for the common failure patterns and the
signals that separate them.

## 5. Test them

- Query the smallest window that covers the onset plus a baseline (the same
  window one day or one week earlier).
- Align timelines: metric step change, first error log line, pod events,
  deploy time. Causes come before effects.
- Prefer rates and percentiles over averages (averages hide throttling and
  tail latency). Restart counts tell you "it restarted", not why.
- A hypothesis is **confirmed** when two independent signal types agree and
  the timing fits; **ruled out** when a prediction clearly fails; otherwise
  it stays open.
- Stop when one hypothesis is confirmed and the others are ruled out, or when
  further queries can't change the conclusion. Say which.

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
Gaps: <signals that were missing or inaccessible>
```

Keep it short; the user can ask for the raw output. Don't hedge a finding the
evidence clearly supports, and don't upgrade one it doesn't.
