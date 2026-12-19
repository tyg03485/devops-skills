# Investigation environment (PRIVATE)

> Copy to `~/.config/devops-skills/investigation.md` (or `.agents/investigation.md`
> in a private repo) and fill in. Never commit the filled-in file to a public repo.
> The ai-infra-investigate skill reads it before running any query.

## Environments

| Env | Kube context (read-only) | Cloud account / project / subscription | Notes |
|---|---|---|---|
| prod | `<context>` | `<id>` | |
| staging | `<context>` | `<id>` | |

## Metrics

| Env | Backend | Base URL | Auth |
|---|---|---|---|
| prod | VictoriaMetrics / Prometheus / ... | `https://metrics.example.com` | `<how: header from env var, gcloud token, port-forward run by the user, ...>` |

## Logs

| Env | Backend | Base URL / workspace | Auth |
|---|---|---|---|
| prod | VictoriaLogs / Loki / Elasticsearch / cloud logging | | |

## Traces and LLM observability

| Env | Tool | URL | Notes |
|---|---|---|---|

## Service map

| Component | Product | Namespace / service | Metrics job or prefix | Log stream selector |
|---|---|---|---|---|
| LLM gateway | | | | |
| Gateway DB | | | | |
| Gateway cache | | | | |
| Tracing backend | | | | |
| Self-hosted serving | | | | |

## Known quirks

- <e.g. log timestamps are in UTC; gateway logs omit the tenant on errors; metric X resets on deploy>
