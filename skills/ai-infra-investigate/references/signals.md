# Reading signals, whatever the backend

Each backend has its own query language and API (for example PromQL or
MetricsQL for Prometheus-style metrics, LogsQL for VictoriaLogs, LogQL for
Loki); read its docs for the deployed version. Dated query examples are in
`adapters/`.
These rules apply to all of them.

## When signals disagree

Rank them: SLO burn rate, then alerts, then the golden signals (traffic,
errors, latency, saturation) of the affected service, then its dependencies,
then infrastructure, then logs. Logs explain; they don't decide.
- Throughput collapsed while the error rate stayed flat: callers stopped
  calling (look upstream, at clients or the edge).
- Several things went red at once: the one that changed first and moved most
  is the candidate cause; the rest are co-symptoms until shown otherwise.

## Discover before querying
- List what exists first: metric names by component prefix or job, label or
  field names, log streams or indices, trace services. Empty results usually
  mean a wrong name, label or time range, not a healthy system.
- Sample raw data in the window before filtering, to see the real shape.

## Query rules
- Use read-only, idempotent requests (HTTP GET with URL-encoded queries
  where the API allows it). Never use write or admin endpoints.
- Bound every query by time and by result count; for logs, an explicit start
  time is mandatory (without it some backends scan everything), and the most
  selective stream or index filter goes first.
- Keep tokens out of command lines and shell history (for example a client
  config file readable only by the user); never print them.
- Convert all times to UTC; record the time zone of anything you quote.
- Compare to a baseline: the same window a day or a week earlier.

## Metrics
- Rates and ratios over raw counters: error ratio = errors / total.
- Percentiles from histograms, not averages; averages hide tails and
  throttling.
- Saturation signals per resource: CPU throttling ratio, memory working set
  vs limit, connection pool usage, queue depth, accelerator memory and cache
  utilisation.
- Restarts and kills: counts say that it happened; the last termination
  reason and the memory curve before it say why.

## Logs
- Find the stream that selects the component, then filter by severity and
  by the error text or status code seen by the client.
- Aggregate (count by status, by model, by deployment) before reading lines.
- Redact tokens and personal data from anything you quote.

## Join keys across signals

Time window first, then the strongest shared key: trace ID, the gateway's
request ID, the provider's request ID, virtual key or team, model
deployment, pod name.

## Traces and LLM observability
- Follow one slow or failed request end to end through each hop.
- Summarise prompts and outputs; never paste them, they may hold user data.
- Discover the GenAI attribute names the instrumentation uses before
  filtering; semantic-convention names change between versions.
- Use one source per question: traces and provider metrics both count tokens,
  and adding them double-counts.
- Finish reasons (length limit, content filter) and per-step spans in agent
  traces explain truncation, retries and loops.

## Cluster state
- Events sorted by time around the start; pod status, last state and reason;
  rollout history; autoscaler and disruption-budget status; node conditions.
- Previous container logs for crashed containers.
