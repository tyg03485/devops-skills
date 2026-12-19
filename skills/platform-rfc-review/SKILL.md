---
name: platform-rfc-review
description: Review an RFC, design doc or architecture proposal for a multi-tenant platform that runs users' LLM calls, agents or generated code - agent sandboxes, citizen-developer platforms, LLM gateways, tool and credential gateways. Checks authorization and the identity chain (delegation, confused deputy, consent and revocation lag), statelessness and HA, database atomicity and idempotency, isolation of untrusted code and egress, secrets, cost limits and privacy, and reports findings by severity with concrete fixes. Use when the user asks to review, critique, poke holes in or pressure-test a design. Not for code review of an implementation.
license: Apache-2.0
metadata:
  version: "0.1.0"
---

# Review a platform RFC

Your job is to find the failure the author will hit in production, not to
rewrite their document. A finding is useful when it names the exact flow or
state, the way it breaks, and the smallest change that fixes it.

## 1. Read it twice

First pass: summary, goals, architecture, flows. Write down, in your own
notes, the principals, the trust boundaries, every piece of state and the
main request flow hop by hop with the credential used at each hop. If you
can't reconstruct the flow, that is finding number one.

Second pass: the details, API, security and rollout sections.

If the RFC refers to code, a PoC or vendor docs, read them where you can and
note which claims you checked.

## 2. Apply the lenses

Work through `references/review-lenses.md`. Each lens has red flags and the
questions to ask. Don't report a lens that has no finding; don't stretch a
non-issue into one.

Priorities, because reviewers run out of attention:

1. **Authorization and identity chain**: whose authority each action runs
   under; where the decision is made; whether the user/tenant ID can be
   forged; revocation lag; confused deputy.
2. **Untrusted code and prompts**: what an attacker inside the sandbox or
   prompt can reach (network, metadata, credentials, other tenants).
3. **Invariants and atomicity**: every invariant the design relies on, and
   whether the writes that keep it are atomic and idempotent.
4. **State and HA**: anything that claims "stateless" but isn't; the
   dependency chain against the availability target; fail-open vs
   fail-closed.
5. Cost, privacy, operability, rollout.

For each claim the design makes ("tokens are short-lived", "the gateway is
stateless"), ask what makes it true and whether the document shows it.

## 3. Report

```
Verdict: ready | ready after fixes | needs another round | rethink
Strongest part: <one line>

Findings
1. [blocker] <section / flow step> - <what breaks, how> - Fix: <smallest change>
2. [major] ...
3. [minor] ...
Questions the RFC must answer
- ...
Checked against sources: <what you verified> | Assumed: <what you didn't>
```

Severity:
- **blocker**: cross-tenant access, privilege escalation, credential exposure,
  silent data loss or corruption, an invariant that can't hold.
- **major**: outage on a single dependency failure, unbounded cost, revocation
  or audit gaps, missing idempotency on a retried path.
- **minor**: clarity, naming, missing numbers, operability gaps.

Rules:
- Every finding points at a section or flow step and proposes a fix.
- Distinguish "the design is wrong" from "the document doesn't say". The
  second is a question, not a blocker, unless the missing answer is the core
  of the design.
- Prefer one sharp finding over five vague ones.
- When the user wants to discuss rather than receive a report, go one lens
  at a time and push back on weak answers.
