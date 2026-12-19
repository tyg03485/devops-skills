---
name: postmortem-write
description: Write a blameless incident postmortem (post-incident review, PIR, retrospective, lessons learned, RCA document) from an investigation report, alert history, deploy log, chat timeline and impact data - summary, quantified impact with error-budget cost, detection audit, response timeline with time-to-detect and time-to-mitigate, root cause and contributing factors, what went well and badly, and action items that prevent, detect or mitigate with an owner and due date, plus runbook updates. Use after an incident is resolved, when the user asks for any of those documents, or wants to turn an ai-infra-investigate result into one. To find the cause of an ongoing problem use ai-infra-investigate. Drafts only; publishing and assigning owners stay with the user.
license: Apache-2.0
metadata:
  version: "0.1.0"
---

# Write a postmortem

Target task: after an incident is over, produce the document the team will
review and the action items it will track. A good postmortem lets someone who
wasn't there understand what happened, why the system allowed it, and what
will be different next time. It is about the system, never about who to blame.

## 0. Collect the inputs

Ask for, or find, only what exists:

- The investigation result (for example the report from **ai-infra-investigate**).
- Alert and paging history, dashboards' key graphs, deploy and change logs.
- The incident channel or ticket timeline (who noticed what, when, which
  actions were taken).
- Impact numbers: error rate, affected requests/users/tenants, duration,
  SLO budget burned, revenue or cost if known.
- The team's postmortem template and severity scale, if the repo or the
  private conventions file has them. Otherwise use
  `references/template.md` and the fallback severity scale in it.
- The configuration as it was at incident time (for example the deployed
  version and config revision), so later changes don't rewrite history.

Don't invent timestamps, numbers or quotes. Missing data becomes a marked gap.

## 1. Build the timeline first

One table, UTC (local time in brackets if the team works in one zone), with
these milestones marked: **trigger** (the change or event that started it),
**impact start**, **detected** (first alert or human report), **acknowledged**,
**mitigated** (impact stopped), **resolved** (root cause fixed or safe), and
every decision in between. Compute time to detect, to mitigate and to resolve.

Each row names a role ("on-call engineer", "gateway owner"), not a person,
unless the team's own template does otherwise. Mark each response action as
helped, no effect or made worse, and record when severity was raised or
lowered.

Quantify impact including the error budget: minutes of budget consumed
against the SLO target for the window, and what the team's budget policy
says happens next.

## 2. Explain why, as a chain of conditions

- **Trigger**: what changed or happened.
- **Root cause(s)**: the conditions without which the trigger would have been
  harmless. Ask "why was that possible?" until you reach something the team
  can change (a missing check, a default, a capacity limit, an unclear
  ownership). Several causes are normal; don't force one.
- **Contributing factors**: what made it worse or slower (alert gaps, missing
  runbook, retries that amplified load, confusing dashboard).
- **Detection and response**: why it took as long as it did to notice and to
  fix. Run a detection audit: which alert should have fired; did it exist,
  did it fire, was it routed to the right people, was the rule itself
  erroring, and did its runbook help?

Language rules (blameless):
- Describe decisions with the information people had at the time.
- "The deploy pipeline allowed X" instead of "engineer A forgot X".
- No "human error" as a root cause; ask what made the error easy.
- Keep facts and interpretation apart; mark guesses as guesses.

## 3. Action items that change the system

Each item is one concrete change, with:
- **Type**: prevent (stop recurrence), detect (notice sooner), mitigate
  (smaller blast radius or faster recovery), or process.
- **Owner role** and **due date** placeholders for the user to fill.
- **Done when**: a checkable result ("alert fires in staging drill").

Reject vague items ("be more careful", "improve monitoring"). Prefer a few
high-leverage items to a long list. Link each item to the cause or factor it
addresses; a cause with no item is a decision the review must make
explicitly.

Recommend runbook or alert changes the incident showed were missing, as
action items. For a new or rewritten runbook, use
`references/runbook-skeleton.md`; a runbook is done when its commands are
copy-pasteable, someone other than the author has followed it, and the alert
links to it.

## 4. Write it and hand over

Fill the template. Keep the summary to five sentences a manager can read
alone. Put raw queries, logs and graphs in an appendix, with secrets and
personal data removed.

Hand the user: the file path, the summary, the action items table, and the
gaps you couldn't fill. Don't publish it, file tickets or tag people unless
they ask for that specific step.
