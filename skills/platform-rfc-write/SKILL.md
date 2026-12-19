---
name: platform-rfc-write
description: Draft an RFC or design doc for a multi-tenant platform where many users run LLM calls, agents or their own generated ("vibe-coded") code - internal developer or citizen-developer platforms, agent sandboxes, LLM gateways, tool and credential gateways. Forces the hard parts first - trust boundaries and the identity chain, where every piece of state lives, atomicity of the invariants, isolation of untrusted code, cost and quota limits - and separates verified facts from assumptions. Use when the user asks to write, draft or structure an RFC, design doc or proposal for such a system. For reviewing an existing design use platform-rfc-review.
license: Apache-2.0
metadata:
  version: "0.1.0"
---

# Write a platform RFC

A good RFC for a multi-tenant platform answers, before anything else:
**who is acting, on whose behalf, with what authority, against which state,
and what happens when a piece fails.** Diagrams and API shapes follow from
those answers. Most bad designs are good diagrams with those answers missing.

## 1. Find the house style

- Look for an RFC directory, template or contributing guide in the repo
  (`rfcs/`, `docs/design/`, `AGENTS.md`). If there is one, use its sections,
  numbering and status lifecycle exactly. Otherwise use
  `references/rfc-template.md`.
- Keep the document generic if the repo says so (no internal system names,
  no real hostnames, IDs or tokens). Use placeholders like `example.com`.

## 2. Interview, briefly

Ask only what you cannot find in the conversation, linked docs or code.
The minimum you need:

1. The problem and who has it (with a number if one exists: users, requests,
   cost, incidents).
2. Actors: end users, the platform's own services, agents/sandboxes, external
   SaaS, admins. Which of them run **untrusted** code or prompts?
3. Hard constraints: latency, availability target, data classes (PII,
   secrets), compliance, budget, the substrate it must run on.
4. What already exists and must be reused.

## 3. Answer the design questions first

Fill `references/design-questions.md` in rough notes before writing prose.
Each answer is either **verified** (you read the code, doc, or vendor
reference: cite it) or **assumed** (say so). Unknown answers become
Open questions, not guesses written as facts.

The questions cover, in order: trust boundaries and the identity chain;
authorization decision points; state inventory and HA; invariants and
atomicity; isolation of untrusted code and egress; secrets; cost and quotas;
privacy and data retention; failure modes; operability; rollout.

## 4. Write the RFC

- **Summary first**, in five sentences or fewer: problem, proposal, the one
  decision a reviewer must agree with.
- **Goals and non-goals** with numbers where possible ("revocation takes
  effect within 2 minutes", not "fast revocation").
- **Architecture**: a component list with one line each, then request flows
  as numbered steps that name the credential used at every hop. A sequence
  diagram (Mermaid) helps; it never replaces the numbered flow.
- **State**: a table of every piece of state, its owner, its store, its
  consistency need and what happens if that store is unavailable.
- **API**: request/response shapes for the interfaces that cross a trust
  boundary, with the authn/authz check each endpoint does.
- **Security considerations**: threat model per trust boundary (what an
  attacker controls, what they can reach, what stops them). Untrusted code and
  prompt injection are assumed, not hypothetical.
- **Alternatives considered**: at least two real ones, with why not.
- **Rollout**: phases, flags, migration, how to roll back.
- **Open questions**: design questions only; tasks go to the tracker.

Write in plain sentences. Mark every value that came from vendor docs or
code with its source, and every unconfirmed value "to confirm".

## 5. Review before handing over

If the **platform-rfc-review** skill is installed, run it on your draft and
fix the blockers before showing the user. Otherwise walk the design
questions again and list what is still assumed.

Hand the user: the file path, the summary, the top three risks, and the open
questions that need a decision from them.
