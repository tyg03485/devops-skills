# Workload classes

Optimise per class, not per model. A class is traffic that shares the same
quality bar, latency need and constraints, so one scenario fits all of it.

## How to classify

Use tags/routes/keys if callers send them; otherwise infer from data and ask
the owning team to confirm.

| Dimension | Values | Signals in data |
|---|---|---|
| Task | chat/assistant, coding, agentic tool use, extraction/classification, summarisation, RAG answer, translation, embeddings, evaluation/judging, batch transform | route or tag, tool-call counts, output length, endpoint (chat vs embeddings) |
| Token shape | input-heavy (long context, short answer), output-heavy (generation), balanced | input/output token ratio per request |
| Latency need | interactive (TTFT matters), near-real-time, offline | caller type, time of day, streaming flag |
| Quality bar | best available, good enough, deterministic format | owner's statement, existing evals, retry/correction rate |
| Context length | p50 / p95 input tokens | token columns |
| Tool use / structured output | none, JSON schema, multi-step tools | request params, tool-call fields |
| Data constraints | PII, customer data, residency, contract-limited providers | owner, data classification |
| Volume | requests/day, tokens/day, cost share | breakdown script |

## Typical classes and the levers that usually matter

These are starting hypotheses, not answers. Confirm each with data and an eval.

| Class | Usually decides cost | Levers to try |
|---|---|---|
| Interactive assistant / chat | output tokens, model tier | mid-tier default with escalation, prompt caching for system prompt, output length limits |
| Agentic tool use | number of steps, context growth | step and token caps, context trimming, small model for planning/tool selection where evals allow, cache tool schemas |
| Coding assistance | long context, frontier quality bar | prompt caching on repo context, frontier only where evals show the gap |
| Extraction / classification / routing | volume | small models, structured output, batch for backfills, response cache for repeats |
| RAG answering | retrieved context size | better retrieval (fewer, better chunks), mid-tier model, prefix caching |
| Summarisation of long documents | input tokens | long-context mid-tier, map-reduce with small model, batch if offline |
| Embeddings | volume, re-embedding | cache by content hash, only re-embed changed content, cheaper embedding models after a retrieval eval |
| Evaluation / LLM-as-judge | volume x judge tier | sample instead of judging everything, batch, cheaper judge validated against human labels |
| Offline batch transforms | everything | provider batch APIs, off-peak self-hosted capacity |

## Scenario card (one per class)

```
Class: <name>   Owner: <team>   Share: <cost %, volume %>
Constraints: <providers allowed, residency, latency SLO, quality bar>
Current: <models, routing, caching>  Cost/month: $X
Proposed primary: <model/tier> (snapshot <date>)  Why: <fit>
Fallbacks: <chain>  Cascade/auto-route: <rule or none>
Caching: <prompt/response/semantic/none>  Batch: <yes/no>
Est. cost/month: $Y (arithmetic)  Saving: $X-$Y
Eval plan: <sample size, pass criteria, shadow/canary, rollback trigger>
```
