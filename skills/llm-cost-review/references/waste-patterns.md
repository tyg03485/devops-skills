# LLM spend waste patterns

For each: how to see it in the data, what it usually costs, and the fix.
Discount levels for caching and batch processing differ by provider and
change; read the provider's current pricing page before estimating.

## 1. Retries and fallbacks multiplying calls
- See: upstream calls per client request > 1; spend rising with error rate;
  fallback models appearing in the mix during incidents.
- Fix: cap retries, retry only on retryable errors, add jitter and budgets,
  make fallbacks go to cheaper or equal-price models, alert on fallback rate.

## 2. Failed requests that still burn tokens
- See: status != success with non-zero input tokens or cost; timeouts on long
  generations (output tokens billed, response never delivered).
- Fix: client timeouts longer than the gateway's; stream long outputs;
  validate input size before calling; stop retrying non-retryable 4xx.

## 3. Repeated prompts
- See: same prompt hash many times (script `--hash`); identical system prompt
  prefix on most requests.
- Fix: response cache for exact repeats (only where outputs may be reused);
  provider prompt/prefix caching for long static prefixes (put static content
  first, variable content last); measure hit rate before estimating savings.

## 4. Oversized model for the task
- See: frontier models on short-output tasks (classification, extraction,
  routing, tagging, embeddings-like use); low output tokens per request on an
  expensive model.
- Fix: route by use case to a smaller model after an eval on real samples;
  cascade (small model first, escalate on low confidence).

## 5. Bloated prompts and outputs
- See: input tokens per request growing over time on one route (accumulating
  chat history, whole documents pasted, verbose tool schemas); outputs far
  longer than used.
- Fix: retrieval instead of whole documents, history summarisation or
  windowing, trimmed tool definitions, `max_tokens` and output format
  constraints.

## 6. Agent loops and runaway jobs
- See: one key/session with hundreds of near-identical calls in minutes;
  night-time spend from a scheduled job; long tool-call chains.
- Fix: max steps, max tokens and max cost per run; per-key rate limits;
  alerts on spend rate per key.

## 7. Work that could be batched
- See: offline or nightly jobs calling synchronous APIs (evaluation, backfills,
  bulk classification).
- Fix: the provider's batch API where offered (lower price, higher latency).

## 8. Idle and unowned keys
- See: keys with spend but no owner/team tag; dev or test keys with production
  volumes; keys of people who left.
- Fix: require team tags and budgets on every key; expire unused keys.

## 9. Missing budgets and attribution
- See: spend not attributable to a team (shared keys); no per-team budgets.
- Fix: per-team keys or tags, soft and hard budgets, monthly report.

## 10. Self-hosted capacity waste
- See: GPU utilisation low most of the day; replicas pinned at max; large
  models served for low traffic.
- Fix: scale to traffic (including to zero where cold start is acceptable),
  smaller or quantised models, share GPUs, or move low traffic to an API.
