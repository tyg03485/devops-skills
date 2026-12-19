# RFC NNNN: <title>

| Status | Date | Scope |
|---|---|---|
| Draft | YYYY-MM-DD | <components affected> |

## 1. Summary

<Five sentences or fewer: problem, proposal, the one decision reviewers must agree with.>

## 2. Goals and non-goals

Goals (measurable where possible):
- G1 ...

Non-goals:
- N1 ...

## 3. Background

<What exists today, why it is not enough, numbers if any. Sources cited.>

## 4. Architecture

### Components
| Component | Responsibility | Stateless? | Trust level |
|---|---|---|---|

### Main flow
1. <actor> -> <component>: <what>, authenticated with <credential, issuer, audience, lifetime>
2. ...

```mermaid
sequenceDiagram
  participant U as User
  participant P as Platform
```

### State
| State | Owner | Store | Consistency need | If store is down |
|---|---|---|---|---|

### Invariants
- I1 <sentence>. Enforced by <transaction / constraint / idempotency key / ...>.

## 5. API

<Endpoints or messages that cross a trust boundary. For each: request, response, authn, authz check, idempotency.>

## 6. Security considerations

Per trust boundary: what the attacker controls, what they can reach, what stops them.
Cover: identity chain, authorization, untrusted code isolation, egress, secrets, prompt injection, audit.

## 7. Alternatives considered

| Option | Why not |
|---|---|

## 8. Rollout

Phases, flags, migration, rollback.

## 9. Open questions

- Q1 <design question, with the options and what decides it>

---
Verified vs assumed: values marked "to confirm" have not been checked against a source.
