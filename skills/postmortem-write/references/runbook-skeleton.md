# Runbook: <alert or symptom>

| Owner | Linked alert(s) | Last reviewed | Last exercised |
|---|---|---|---|
| <team> | <alert name> | YYYY-MM-DD | YYYY-MM-DD |

## Symptoms
<What the on-call engineer sees: the alert text, dashboards, user reports.>

## Impact
<Who is affected and how badly while this is happening.>

## Diagnosis
1. <Read-only check> -> expected output when healthy: <...>; when broken: <...>
2. ...

## Mitigation options
| Option | Use when | Steps | Risk |
|---|---|---|---|
| <roll back / fail over / scale / shed load> | <condition> | <copy-pasteable steps> | <what can go wrong> |

## Verification
<How to tell the mitigation worked: which signal returns to which range.>

## Escalation
<Who to page next, when, and with what information.>

## Quality gate
- Commands are copy-pasteable and use placeholders only where unavoidable.
- Someone other than the author has followed it end to end.
- The alert links to this runbook.
