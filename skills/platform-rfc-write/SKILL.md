---
name: platform-rfc-write
description: Draft an RFC, design doc, proposal or ADR for a multi-tenant platform where many users run LLM calls, agents or their own generated ("vibe-coded") code - internal developer or citizen-developer platforms, agent sandboxes, LLM gateways, tool and credential gateways - even if the user doesn't say RFC ("write up the design", "architecture for X", "threat model this"). Forces the hard parts first - trust boundaries and the identity chain, where every piece of state lives, atomicity of the invariants, isolation of untrusted code, cost and quota limits - separates verified facts from assumptions, and tests the draft with a fresh reader. For a single-service design, use it and skip what doesn't apply. To critique an existing design use platform-rfc-review.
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

1. Ask the frame: what kind of document, who reads it, what decision or
   effect it should produce, and whether a template applies.
2. Invite a free-form dump of context (and read any linked docs, threads or
   code yourself first, so you don't ask what is written down).
3. Then ask 5-10 numbered gap questions the user can answer in shorthand.
   The minimum you need: the problem and who has it (with a number if one
   exists); the actors, and which of them run untrusted code or prompts;
   hard constraints (latency, availability, data classes, compliance,
   budget, substrate); what exists and must be reused.
4. Stop interviewing when you can ask about edge cases and trade-offs
   without needing the basics explained.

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

Write a skeleton of every section with placeholders first. Draft the
section with the most unknowns first (usually Architecture or Security) and
the Summary last; keep the document order. For Alternatives and Threats,
list many candidates, then let the user keep, drop or merge them. Make
targeted edits rather than reprinting the whole document, and when it is
mostly done, make one pass for contradictions, repetition and filler.

- **Summary first**, in five sentences or fewer: problem, proposal, the one
  decision a reviewer must agree with.
- **Goals and non-goals** with numbers where possible ("revocation takes
  effect within 2 minutes", not "fast revocation").
- **Architecture**: a component list with one line each, then request flows
  as numbered steps that name the credential used at every hop. A sequence
  diagram (as text-based diagram source, so it can be reviewed in a diff) helps; it never replaces the numbered flow.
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

## 5. Test with a fresh reader, then review

The author's context leaks into a self-review. Where the harness supports
subagents, give one **only the document** and ask it to: reconstruct each
hop of the main flow with the credential used there, rebuild the state
table, answer 5-10 questions a reviewer would ask, and list ambiguities,
assumed knowledge and contradictions. Fix what it trips on. Without
subagents, do the same pass yourself, reading only the document.

Then, if the **platform-rfc-review** skill is installed, run it on the draft
and fix the blockers before showing the user. Otherwise walk the design
questions again and list what is still assumed.

Hand the user: the file path, the summary, the top three risks, and the open
questions that need a decision from them.
