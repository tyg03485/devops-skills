# Go-live readiness (new service or major change)

Use when the question is "is this ready for production?" rather than "is
this diff right?". Each item is a goal with the evidence to ask for. A
missing item is a finding unless the owner accepts the risk in writing.

## Ownership
- [ ] A named owning team and an on-call rotation that can be paged.
- [ ] Escalation path, including for the platform and upstream dependencies.

## Service levels and alerting
- [ ] SLIs that reflect user experience (availability, latency, correctness
      for the main user journeys), measured where users see them.
- [ ] SLO targets set from a measured baseline, not wishes; the error budget
      in minutes per window is written down, with what happens when it runs out.
- [ ] Burn-rate alerts over a fast and a slow window, each linked to a
      runbook, plus an alert when the SLI stops reporting data.
- [ ] Dashboards for the golden signals and the main dependencies.

## Capacity and performance
- [ ] Load test evidence at about twice expected peak, with the bottleneck
      identified and headroom stated.
- [ ] Autoscaling tested from minimum to expected peak; scale-up time
      measured against the traffic ramp.
- [ ] Quotas and downstream limits (databases, model providers, NAT, rate
      limits) checked at peak.

## Resilience
- [ ] Timeouts on every outbound call, retry budgets, and circuit breaking or
      load shedding for dependencies that can slow down.
- [ ] Behaviour defined for each dependency outage (fail open/closed,
      degraded mode, queueing), and tested.
- [ ] Survives the loss of a node and a zone; disruption budget allows upgrades.

## Data
- [ ] Backups exist and a restore was tested against the stated recovery
      point and recovery time objectives.
- [ ] Data classification known; retention and deletion paths exist.

## Change and rollback
- [ ] Rollback plan: trigger (which signal, which threshold), method, expected
      time, data or schema concerns, and how to verify it worked.
- [ ] Progressive delivery (canary or staged rollout) with automatic or
      clearly owned abort criteria.

## Security
- [ ] Threat model for the service reviewed (see design-review.md).
- [ ] Secrets, identity, network policy and image provenance meet the
      platform baseline.

## Operations
- [ ] Runbooks for each paging alert: symptoms, diagnosis with expected
      output, mitigation options and when to use each, verification,
      escalation; tested by someone other than the author.
- [ ] Logs, metrics and traces reach the platform's backends with the
      required labels and without personal data.
