# Failure playbooks for AI infrastructure

Each playbook: the competing hypotheses and the signals that separate them.
Metric and log names differ by product and version: discover them first
(see signals.md).

## P1. 429s / rate limited

| Hypothesis | Separating signals |
|---|---|
| Provider TPM/RPM limit or capacity | 429 body from provider; upstream 429 by model/deployment; our request and token rate rose, or provider status page shows degradation |
| Gateway budget or rate limit (per key/team) | gateway's own message; no upstream call; only some keys affected |
| Retry/fallback amplification | upstream calls per client request > 1 and rising; 429s spread across fallback models |
| A single noisy tenant or agent loop | one key/user dominates request or token rate; same prompt prefix repeating |

## P2. Latency up / timeouts

- Split **time to first token** from **total time**. TTFT up means queueing or
  provider; total up with normal TTFT means longer outputs.
- Find the shortest timeout on the path (client, ingress, gateway, upstream).
  The layer with the shortest one logs the error.
- Check prompt size distribution (long context is slow), provider status,
  gateway CPU throttling, connection pool exhaustion to upstream or DB, DNS
  latency.
- Self-hosted: waiting vs running requests and time to first token from the
  serving engine's own metrics.

## P3. Gateway 5xx

- DB unreachable or slow (key lookups, spend logging): DB connection errors in
  gateway logs; DB CPU/connections at limit; failures on admin endpoints too.
- Cache issues (rate-limit counters, routing state, response cache): cache
  timeouts in logs; evictions; memory at max.
- Bad config reload or deploy: errors start at a rollout; only new pods fail.
- Callback/exporter (observability) blocking the request path: errors mention
  the callback; latency tracks the tracing backend's latency.
- OOM: see P6.

## P4. Wrong model / fallback / routing surprises

- Alias maps to a different deployment after a config change.
- Deployment in cooldown after errors, so traffic shifts to fallbacks (cost
  and quality change, users see "different answers").
- Health checks failing for one region/endpoint.
Signals: gateway logs with the chosen deployment per request; config diff;
per-deployment success counts over time.

## P5. Traces or usage data missing in the observability tool

- Requests succeeded (gateway logs/metrics show them) but traces are missing
  -> pipeline problem, not a serving problem.
- Check SDK/callback errors in gateway logs (auth to the tracing backend,
  payload too large), ingestion queue depth and worker lag, the tracing
  backend's DB/OLAP store and object storage errors, sampling settings.
- Missing ≠ dropped: some pipelines are eventually consistent; compare counts
  after the lag window.

## P6. Restarts, OOM, CPU throttling, scaling

- `describe pod`: last state reason (OOMKilled, Error, liveness failure).
- Memory working set vs limit before the kill; growth pattern (steady = leak
  candidate, spiky = large payloads or batch). Don't call it a leak from one
  OOM.
- Throttling ratio high with average CPU low = limit too tight for bursts.
- HPA: desired vs current replicas, metric used, flapping; PDBs blocking
  drains; node pressure and evictions.
- Probes: liveness that fails under load causes restart storms.

### Kubernetes failure modes worth checking explicitly

| Mode | Pivotal signal | Corroborate with |
|---|---|---|
| CPU throttling mistaken for an app error | high throttled-period ratio with low average CPU | latency spikes aligned with throttling |
| Endpoint removal racing termination | 5xx bursts exactly during rollouts or scale-in | no pre-stop delay; grace period shorter than drain |
| Autoscaler held back by unready pods | desired replicas flat while load rises | readiness failures, slow start-up |
| Quota exhausted | pods not created, "failed create" events | namespace quota usage at limit |
| Admission webhook down | creates/updates rejected cluster-wide | webhook pod or endpoint unavailable, failure policy "fail" |
| Disruption budget deadlock | node drains stuck during upgrades | budget allowing zero disruptions |
| DNS lookup amplification | high DNS query rate and latency for external names | search-domain expansion settings, many short-lived connections |

## P7. Self-hosted serving engines

- Accelerator out-of-memory at load or under long contexts: max context length vs accelerator memory
  utilisation setting; engine logs at startup.
- KV cache full: cache usage near 100%, waiting requests rising, preemptions
  increasing.
- Cold starts: model download/load time on new pods; scale-to-zero settings.
- Node or accelerator faults: hardware error codes in node logs, device
  plugin errors, pods pending for accelerators.

## P8. Cost spike (sudden, during an incident)

- Token usage by key/team/model over time; requests vs tokens per request.
- Retries and fallbacks to pricier models.
- Agent loops: same user/session issuing many near-identical calls.
- Cache hit rate dropped.

## P9. Auth and credential errors

- Provider key expired, revoked or rotated without updating the secret.
- Workload identity / IAM binding changed; token audience mismatch.
- Clock skew on nodes (JWT not yet valid / expired).
Signals: provider 401 bodies, the time the secret last changed (metadata only,
never values), recent IAM changes.

## P10. Database pressure behind the gateway or tracing tool

- Connection pool exhaustion: "too many connections" / pool timeout in logs;
  DB connections at max; often after a replica scale-up (pods x pool size).
- Slow queries / locks during migrations or spend aggregation jobs.
- Disk full on the DB or the OLAP store.

## P11. Observability cost or ingestion spike

- A label or field with a value per request, user, prompt or session
  (unbounded cardinality); histogram bucket explosion; debug logging left on.
- Signals: active series or ingestion rate step change aligned with a deploy;
  top series by label; log volume by stream.
- Suggest (for a human): drop or hash the label at the source or in the
  collector, sample, or move the detail to traces.
