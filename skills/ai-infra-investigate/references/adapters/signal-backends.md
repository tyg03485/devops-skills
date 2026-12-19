# Query syntax for common signal backends (read-only)

> **Adapter: concrete examples, not recommendations.** Written 2026-12.
> Product names, configuration keys, syntax and lifecycle status in this file
> go out of date. Before using anything here, check it against the current
> documentation for the version in use; where they differ, the documentation
> wins. The skill's method does not depend on this file; it only saves lookup
> time for the products named.

Endpoints and auth come from the private investigation file. Always use
`curl -G` with `--data-urlencode` for queries, so the request is a GET and the
read-only guard allows it. Times: RFC3339 UTC or unix seconds.

## Prometheus-compatible metrics (Prometheus, VictoriaMetrics, Thanos, Mimir)

```bash
B=<metrics base URL>        # e.g. https://vm.example.com or .../select/0/prometheus for VM cluster
# discover metric names for a component
curl -sG "$B/api/v1/label/__name__/values" --data-urlencode 'match[]={job=~".*gateway.*"}' | jq -r '.data[]' | head -100
# discover labels on a metric
curl -sG "$B/api/v1/series" --data-urlencode 'match[]=<metric>' --data-urlencode 'start=<t0>' --data-urlencode 'end=<t1>' | jq '.data[:3]'
# range query
curl -sG "$B/api/v1/query_range" --data-urlencode 'query=sum by (status) (rate(<metric>[5m]))' \
  --data-urlencode 'start=<t0>' --data-urlencode 'end=<t1>' --data-urlencode 'step=60' | jq '.data.result'
```

Patterns (PromQL; MetricsQL accepts them too):
- error ratio: `sum(rate(req_total{status=~"5.."}[5m])) / sum(rate(req_total[5m]))`
- p95 latency from a histogram: `histogram_quantile(0.95, sum by (le) (rate(<x>_bucket[5m])))`
- container restarts: `increase(kube_pod_container_status_restarts_total{namespace="<ns>"}[1h])`
- OOM kills: `kube_pod_container_status_last_terminated_reason{reason="OOMKilled"}`
- CPU throttling: `rate(container_cpu_cfs_throttled_periods_total[5m]) / rate(container_cpu_cfs_periods_total[5m])`
- memory vs limit: `container_memory_working_set_bytes / on(pod,container) kube_pod_container_resource_limits{resource="memory"}`
- baseline: append `offset 1d` or `offset 7d` to compare.

## Logs

VictoriaLogs (LogsQL):
```bash
L=<logs base URL>
curl -sG "$L/select/logsql/query" --data-urlencode 'query=_time:30m {namespace="<ns>"} error | limit 50'
curl -sG "$L/select/logsql/query" --data-urlencode 'query=_time:1h {app="<app>"} "429" | stats by (_stream) count()'
# streams and fields that exist
curl -sG "$L/select/logsql/streams" --data-urlencode 'query=_time:1h *'
curl -sG "$L/select/logsql/field_names" --data-urlencode 'query=_time:1h {app="<app>"}'
```

Loki (LogQL):
```bash
curl -sG "$LOKI/loki/api/v1/query_range" --data-urlencode 'query={namespace="<ns>"} |= "error"' \
  --data-urlencode 'start=<t0>' --data-urlencode 'end=<t1>' --data-urlencode 'limit=100'
```

Elasticsearch / OpenSearch: `_search` with a GET body is not allowed by the
guard; use the UI, or the query-string form
`curl -sG "$ES/<index>/_search" --data-urlencode 'q=level:error AND kubernetes.namespace:<ns>' --data-urlencode 'size=50'`.

Cloud logging:
- GCP: `gcloud logging read '<filter>' --freshness=1h --limit=100 --format=json`
- AWS: `aws logs filter-log-events --log-group-name <g> --start-time <ms> --filter-pattern '<p>'`
  or Logs Insights `aws logs start-query` + `aws logs get-query-results`
- Azure: `az monitor log-analytics query -w <workspace-id> --analytics-query '<KQL>'`

## Kubernetes

```bash
kubectl -n <ns> get pods -o wide
kubectl -n <ns> get events --sort-by=.lastTimestamp | tail -50
kubectl -n <ns> describe pod <pod>            # last state, reason, probes, limits
kubectl -n <ns> logs <pod> -c <c> --since=1h --timestamps | tail -200
kubectl -n <ns> logs <pod> -c <c> --previous --tail=200    # the crashed container
kubectl -n <ns> rollout history deploy/<d>
kubectl -n <ns> get hpa,pdb
kubectl top pods -n <ns> --containers
kubectl get nodes -o wide; kubectl describe node <n>   # pressure, allocatable, taints
```

## Traces and LLM observability

- Langfuse, Phoenix, Helicone and similar have UIs and read APIs; use the UI
  link or read endpoints with credentials from the private file. Don't paste
  prompts or outputs that may contain user data into the report; summarise.
- OpenTelemetry traces in Tempo/Jaeger: search by service and time window,
  then follow one slow trace end to end.

## Official skills worth installing alongside

VictoriaMetrics publishes agent skills for MetricsQL and LogsQL queries; use
them for query syntax when installed, and this skill for the method.

## Alert state (read-only GETs; never create or expire silences)

```bash
curl -sG "$B/api/v1/alerts" | jq '.data.alerts[] | {labels, state, activeAt}'      # Prometheus-compatible rule evaluator
curl -sG "$B/api/v1/rules" | jq '.data.groups[].rules[] | select(.health != "ok") | {name, health, lastError}'
curl -sG "$AM/api/v2/alerts" --data-urlencode 'active=true'                          # Alertmanager
curl -sG "$AM/api/v2/silences" | jq '.[] | select(.status.state=="active")'
```

## Metric metadata and existence checks

```bash
curl -sG "$B/api/v1/metadata" --data-urlencode 'metric=<name>'                       # type: counter/gauge/histogram
curl -sG "$B/api/v1/label/namespace/values" | jq -r '.data[]' | grep -x '<ns>'       # does the target exist?
```

## Credentials without leaking them

Put headers in a config file readable only by you and pass it with
`curl -K <file>` (contents like `header = "Authorization: Bearer <token>"`),
so the token is not in argv, process listings or shell history. Never cat
or echo the file.
