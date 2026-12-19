# Design questions for multi-tenant LLM / agent / user-code platforms

Answer each in a line or two. Mark **V** (verified, with source) or **A**
(assumed). Unknown -> Open question.

## 1. Trust boundaries and identity chain
- Name the mechanisms you rely on (for example OAuth 2.0 / OIDC, token
  exchange, mTLS workload identity, sender-constrained tokens) and, for each,
  how it delivers: verified identity per hop, traceable delegation, scoping,
  holder binding, revocation lag, fail-closed behaviour, auditability. Use the
  same questions for any newer paradigm you consider.
- What are the principals? (end user, tenant, platform service, agent or
  sandbox instance, scheduled job, admin, external SaaS)
- Which components run code or prompts the platform does not control?
- For each hop of the main request flow: who authenticates to whom, with what
  credential, minted by whom, with what audience and lifetime?
- Is the downstream call made **as** the user (impersonation) or **on behalf
  of** the user with the actor recorded (delegation)? Where is the actor
  visible in audit logs?
- How is a sandbox/agent instance bound to the user who started it, and where
  is that binding stored? Can it be forged from inside the sandbox?

## 2. Authorization
- Where are the decision points, and what input does each use?
- Is the tenant/user ID always derived from an authenticated credential, never
  from a request field?
- Default deny? What is the admin / break-glass path and how is it audited?
- How is consent (user granting the platform access to their SaaS data)
  recorded, checked and revoked? What is the revocation lag, end to end?
- Confused deputy: can a caller make a privileged component act on a resource
  the caller couldn't touch directly?

## 3. State and HA
- List every piece of state: sessions, bindings, tokens, quotas/spend,
  configs, caches, queues, user artifacts. Owner and store for each.
- Which components are stateless? What makes them so (no local disk state, no
  sticky sessions, no in-memory-only data that matters)?
- Availability target for the whole path; availability of each dependency;
  does the product of the chain meet the target?
- Fail open or fail closed, per dependency? (Authz must fail closed.)
- Timeouts, retries with budgets, backpressure, graceful drain on deploy.
- Zones/regions: what survives losing one?

## 4. Invariants and atomicity
- Write the invariants as sentences ("a user never exceeds their monthly
  budget by more than one request", "a revoked grant is never used after T").
- For each: which writes must be atomic together? Same database transaction,
  or a cross-system write (DB + queue, DB + external API)?
- Cross-system writes: outbox/CDC, idempotency keys, or a saga with
  compensation? Never "write A then write B and hope".
- Retries are at-least-once: is every handler idempotent? Where are the keys?
- Concurrency: unique constraints, optimistic versions, or locks with fencing
  tokens? Any check-then-act (TOCTOU) on quotas or bindings?
- Schema changes: expand/contract so old and new versions run together.

## 5. Untrusted code, LLM and egress
- Isolation tier for user code: container only, sandboxed runtime, VM-level
  isolation (e.g. gVisor, Kata, microVMs), separate node pool, separate cluster/project/account? Why is it enough for the threat?
- Resource limits: CPU, memory, disk, processes, wall time, GPU.
- Egress: allowlist or open? Enforced where (proxy, network policy, firewall)?
  Can the sandbox reach metadata endpoints, the cluster API, internal services?
- Secrets: does any long-lived credential ever enter the sandbox? If yes, why,
  and what is its blast radius?
- Prompt injection: which tools can an injected prompt trigger, and with whose
  authority? Which actions need a human confirmation?

## 6. Cost and quotas
- Per tenant / user / key budgets and rate limits: where enforced, and is the
  accounting atomic under concurrency?
- What stops a runaway agent loop?
- Who pays for retries and fallbacks?

## 7. Privacy and data
- Which data classes flow through (PII, secrets, customer data)? Into which
  stores and logs, including LLM observability/tracing tools?
- Retention and deletion per store; can a user's data be deleted on request?
- Which data goes to third-party model providers, under what agreement?

## 8. Operability
- SLOs and the metrics that measure them.
- What an on-call engineer sees when it breaks; runbooks; kill switches.
- Audit log: who did what, as whom, when, and is it tamper-evident?

## 9. Rollout
- Phases, feature flags, migration of existing users/data, rollback.
