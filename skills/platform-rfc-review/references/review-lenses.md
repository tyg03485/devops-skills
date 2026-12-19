# Review lenses for multi-tenant LLM / agent / user-code platforms

Each lens: what to look for (red flags), questions to ask, typical fixes.
Standards and products are named as examples; the properties and questions
are what the review checks.

## 0. Security properties, whatever the mechanism

Judge every authentication, authorization and delegation mechanism by the
same properties, so today's standards (for example OAuth 2.0 and OpenID
Connect, OAuth 2.0 Token Exchange (RFC 8693), mTLS with workload identity
such as SPIFFE, sender-constrained tokens such as DPoP, policy engines) and
any paradigm that appears later are compared on equal terms:

| Property | Question |
|---|---|
| Authenticated identity at every hop | Is every caller, human or workload, proven by a credential the receiver verifies, not asserted in the request? |
| Delegation is traceable | When a component acts for a user, can the receiver and the audit log tell the user from the actor? |
| Least privilege and scoping | Is each credential limited to one audience, the needed actions, and a short life? |
| Possession, not just bearer | Can a stolen credential be replayed elsewhere, or is it bound to its holder? |
| Revocation and its lag | How quickly does a withdrawn grant stop working end to end, and is that a stated target? |
| Consent and policy are explicit | Where is the decision "may A act for B on C" stored and checked, and by whom? |
| Fail closed | What happens when the issuer, policy store or verifier is unavailable? |
| Auditability | Can you reconstruct who did what, as whom, when, from tamper-evident logs? |
| Blast radius | What does one leaked credential or one compromised component reach? |

When a design proposes a mechanism the reviewer hasn't seen before, fill this
table for it instead of rejecting or accepting it by name.

## 1. Identity chain and authorization

Red flags
- The tenant or user ID comes from a request body, header the client sets,
  query string or a field inside the sandbox, not from a verified credential.
- "The sandbox calls the API with the user's token": the user's long-lived
  credential is inside an environment that runs untrusted code.
- Impersonation where delegation is needed: downstream sees only the user, so
  audit can't tell the user from the agent acting for them.
- A privileged component (gateway, broker, controller) acts on a resource
  named by the caller without checking the caller may access it (confused
  deputy).
- Token audience is missing or broad; a token minted for service A is
  accepted by service B.
- Consent is checked once at creation and never again; revocation relies on
  token expiry with long lifetimes or caches.
- Admin and support paths skip the normal checks without audit.

Questions
- For each hop: credential, issuer, audience, lifetime, and who validates it?
- What binds an agent/sandbox instance to the user who started it, and can a
  recreated or pooled instance inherit someone else's binding?
- What is the worst-case revocation lag end to end (token TTL + cache TTL +
  propagation)? Is that written as a goal?
- Where is the authorization decision logged with both subject and actor?

Fixes
- Derive identity at the edge from a verified token; pass it inward as a
  signed, audience-bound credential (for example an OAuth 2.0 Token Exchange, RFC 8693, with an actor claim
  that records the acting party separately from the subject).
- Keep user credentials outside the sandbox; inject per request at an egress
  proxy or tool gateway that re-checks consent.
- Short-lived tokens (minutes), authz decision cached briefly, event-driven
  cache purge on revoke; state the revocation SLO.
- Bind instance identity to a unique instance ID, not a reusable name; clear
  bindings on delete; re-check on resume.

## 2. Untrusted code, prompts and egress

Red flags
- Plain containers for arbitrary user code with a shared kernel and no
  stronger isolation (sandboxed runtime or VM-level isolation, e.g. gVisor, Kata, microVMs) or separate nodes.
- Open egress, or an allowlist enforced only by an in-sandbox setting.
- Reachable cloud metadata endpoint, Kubernetes API, internal services, or
  other tenants' pods.
- Tools that perform writes (send, delete, pay, merge) callable by the model
  without confirmation, so prompt injection becomes action.
- Service account tokens auto-mounted into user pods.

Questions
- What can code inside the sandbox reach on the network, and who enforces it?
- If the model is fully prompt-injected, what is the worst action it can take
  and under whose authority?
- What stops resource exhaustion (fork bombs, disk fill, GPU hogging) from
  affecting other tenants?

Fixes
- Stronger isolation tier for untrusted code; dedicated node pools; no
  auto-mounted tokens; NetworkPolicy default deny plus egress through a proxy.
- Separate read tools from write tools; require human confirmation or a
  narrower credential for writes.
- Per-tenant quotas at the scheduler and at the gateway.

## 3. State, statelessness and HA

Red flags
- "Stateless" components that keep sessions, bindings, rate-limit counters or
  caches in memory and depend on sticky routing.
- A chain of dependencies (IdP, DB, cache, vault, controller, provider) whose
  combined availability is below the stated target.
- Authorization dependencies that fail open.
- No timeouts or retry budgets; retries multiplying load during an incident.
- Single-zone stores under a multi-zone service.

Questions
- Kill any one replica: what is lost? Kill any one dependency: what happens to
  in-flight and new requests?
- Which dependency failures fail closed, which fail open, and why?
- Where do rate limits and budgets live, and are they shared across replicas?

Fixes
- Move state to a store with the needed consistency; make replicas
  interchangeable; keep only caches that can be lost.
- Dependency availability budget table; cache authz decisions briefly with
  fail-closed on miss.
- Timeouts shorter than the caller's; retry budgets; circuit breakers;
  graceful drain.

## 4. Invariants, atomicity and idempotency

Red flags
- Dual writes: update DB, then publish an event or call an external API, with
  no outbox or recovery path.
- Check-then-act on quotas, budgets or bindings without a lock, constraint or
  conditional write (two concurrent requests both pass the check).
- Handlers that are retried (queues, webhooks, client retries) without an
  idempotency key.
- Token refresh done by several replicas at once with a rotating refresh token
  (the second refresh invalidates the first).
- "Exactly once" claimed over a network.
- Schema migrations that break the previous version still running.

Questions
- List the invariants. For each, which writes keep it, and are they in one
  transaction?
- What happens if the process dies between write 1 and write 2?
- What is the idempotency key for each retried operation, and how long is it
  kept?

Fixes
- Transactional outbox or CDC for DB + event; sagas with compensation for
  multi-service flows.
- Atomic conditional updates (`UPDATE ... WHERE remaining >= cost`), unique
  constraints, or optimistic versions; distributed locks only with fencing
  tokens.
- Single-flight refresh per credential (one owner, others wait or read the
  result).
- Expand/contract migrations.

## 5. Secrets

Red flags
- Long-lived secrets in env vars or files of workloads that run user code.
- Shared static credentials for many users (no per-user attribution).
- Refresh tokens stored without encryption or with broad read access.

Fixes
- Workload identity / federation instead of static keys; secrets broker with
  per-request injection; encrypt token vault with a KMS key; narrow readers;
  audit reads.

## 6. Cost and quotas

Red flags
- No per-tenant/user/key budget; budget checked after the call; retries and
  fallbacks not counted; agent loops unbounded.

Fixes
- Pre-call budget reservation with post-call reconciliation; max steps and
  max tokens per agent run; alerts on spend rate.

## 7. Privacy and data handling

Red flags
- Prompts, completions or tool outputs with PII stored in tracing/observability
  tools with default retention.
- Data sent to model providers without a stated agreement or region.
- No deletion path for a user's data across all stores.

Fixes
- Redaction or hashing before logging; retention per store; data-class
  routing (which models may see which data).

## 8. Operability and rollout

Red flags
- No SLOs or no metrics for them; no kill switch for a misbehaving tenant or
  model; no audit trail; big-bang rollout without flags; no rollback for data
  migrations.

Fixes
- SLOs with burn-rate alerts; per-tenant and per-model kill switches; phased
  rollout behind flags; documented rollback.
