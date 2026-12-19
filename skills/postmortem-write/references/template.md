# Postmortem: <short title>

| Status | Severity | Date of incident | Authors | Review date |
|---|---|---|---|---|
| Draft | <SEV-n per team scale> | YYYY-MM-DD | <roles> | YYYY-MM-DD |

## Summary

<Five sentences or fewer: what users saw, for how long, why, how it was fixed, the most important follow-up.>

## Impact

| Measure | Value | Source |
|---|---|---|
| Duration of user impact | <hh:mm> | |
| Affected requests / users / tenants | | |
| Error rate or latency at peak | | |
| SLO error budget consumed | <minutes of budget, % of window budget> | |
| Budget policy consequence | <e.g. feature freeze, reliability work> | |
| Cost / revenue impact | <if known> | |

## Timeline (UTC)

| Time | Event | Milestone | Effect of action |
|---|---|---|---|
| HH:MM | <trigger: change or event> | trigger | |
| HH:MM | <impact begins> | impact start | |
| HH:MM | <alert / report> | detected | |
| HH:MM | <on-call acknowledges> | acknowledged | |
| HH:MM | <decision / action> | | helped / no effect / made worse |
| HH:MM | <impact stops> | mitigated | |
| HH:MM | <root cause fixed or made safe> | resolved | |

Time to detect: <..>  Time to mitigate: <..>  Time to resolve: <..>

## Root cause and contributing factors

**Trigger.** <...>

**Root causes.**
1. <condition that let the trigger cause harm>

**Contributing factors.**
- <what made it worse or slower>

**Detection audit.**
| Question | Answer |
|---|---|
| Which alert should have fired first? | |
| Did it exist? Did it fire? When? | |
| Was it routed to the right people? | |
| Was the alert rule healthy (not erroring)? | |
| Did its runbook help? | |

**Detection and response.**
- <why detection took as long as it did; what helped or slowed mitigation>

## What went well

- <...>

## What went poorly

- <...>

## Where we got lucky

- <things that could have made it much worse>

## Action items

| # | Action | Type | Addresses | Owner | Due | Done when | Tracking |
|---|---|---|---|---|---|---|---|
| 1 | <concrete change> | prevent / detect / mitigate / process | root cause 1 | <role> | YYYY-MM-DD | <checkable result> | <ticket> |

## Open questions and gaps

- <data that was missing, disagreements to settle in review>

## Appendix

<Key graphs, queries and log excerpts, with secrets and personal data removed.>

## Fallback severity scale (when the team has none)

Pick the highest that applies; record changes of severity in the timeline.
1. Data loss, data exposure or a security breach.
2. Full outage of a user-facing service.
3. More than half of users or requests affected.
4. More than a tenth affected, or a key journey broken with no workaround.
5. Limited impact with a workaround.
