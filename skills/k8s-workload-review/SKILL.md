---
name: k8s-workload-review
description: Review Kubernetes workloads and platform designs. Use for a workload change (manifests, Helm charts and values, Kustomize overlays), a production-readiness or go-live review of a new service, or a design question such as tenancy and isolation, admission and network policy, which service-mesh model (e.g. Istio, Linkerd, Cilium) or service-routing data plane fits, or how to run streaming LLM gateways and accelerator-backed model servers - even if the user just says "is this ready for prod" or pastes a chart. Judges options against goals and criteria (security, data-plane performance, scale, lifecycle status, resources, availability, shutdown, health checks, supply chain, identity), treats named mechanisms as examples, verifies version-dependent facts against current docs, and asks for measurements over vendor benchmarks. Cloud resources in Terraform belong to iac-review. Read-only.
license: Apache-2.0
metadata:
  version: "0.2.0"
---

# Review a Kubernetes workload or platform design

Two target tasks, pick by the request:

- **Change review**: a pull request that adds or changes a workload. Follow
  sections 0-3 below.
- **Go-live readiness**: "is this service ready for production?" Use
  `references/readiness.md` (ownership, SLOs and burn-rate alerts, load
  evidence, resilience, backups, rollback plan, runbooks) together with the
  change review of its manifests.
- **Design review**: a question about how something should run: tenancy and
  isolation, security controls, which service mesh or kube-proxy mode, how to
  run an LLM gateway or GPU model server, capacity and autoscaling. Follow
  `references/design-review.md`: threat model first, then security
  architecture, data plane, performance, scheduling and reliability, each as
  a trade-off with the measurement that would settle it.

In both, judge options against goals and criteria, never by name. The
options themselves (for example kube-proxy modes such as iptables, IPVS or
nftables, eBPF datapaths, mesh data-plane models, sandboxed runtimes, policy
engines, linters) change across releases: enumerate what is currently supported
upstream and by the user's managed offering, and state lifecycle facts
(deprecated, scheduled for removal, generally available, default) only after
reading current docs, with version and date. A mechanism that was the fast
choice a few releases ago can be deprecated today. Treat vendor benchmarks as
claims and recommend measuring on the user's own traffic.

## Change review

Target task: a pull request that adds or changes a workload in a cluster
(Deployment, StatefulSet, DaemonSet, Job/CronJob, plus their Service,
Ingress/Gateway, HPA, PDB, NetworkPolicy, ServiceAccount). The goal is to
catch what will hurt in production: pods killed mid-request, a rollout that
takes the service down, a pod that runs as root, a cluster that can't
schedule the new pods.

## 0. Gather inputs

1. The diff (`git diff <base>...HEAD`) and the PR description for intent.
2. Render what will actually be applied, because templates hide the
   result: run the repo's own templating or overlay tool for every
   environment whose inputs the diff touches, for base and head, and compare
   the rendered manifests, not just the templates.
3. Optional private rules: the "Kubernetes workloads" section of the
   conventions file (`.agents/infra-conventions.md` in the repo or a parent,
   else `${DEVOPS_SKILLS_CONFIG:-~/.config/devops-skills}/infra-conventions.md`):
   required labels, namespace Pod Security levels, allowed registries,
   ingress classes, default resource policy. Without it, review against
   general practice and say convention checks were skipped.
4. Optional, read-only cluster context when the user allows it: the
   namespace's Pod Security labels, existing PDBs and HPAs, node pools and
   their taints, current resource usage (`kubectl top`), LimitRange and
   ResourceQuota. Never `apply`, and don't run `kubectl diff` unless the user
   says server-side dry runs are fine in that cluster.

## 1. Run the checks the repo already has

Run the schema validation, linters and policy tests that the repo's CI runs
(or that are installed locally) on the rendered YAML. Report their findings
once, merged with yours; don't repeat a finding in two places.

## 2. Walk the checklist

Use `references/checklist.md`, section by section, only for what the change
touches. The checks that most often matter, in order:

1. **Will it schedule and fit?** Requests set; memory limit set; requests
   sized from observed usage, not guessed; node selectors, tolerations and
   GPU resources match a node pool that exists; quota allows the new total.
2. **Will a rollout or node drain cause an outage?** Replicas >= 2 for
   serving workloads; PDB that allows at least one disruption; HPA minimum
   compatible with the PDB; spread across zones/nodes; `maxUnavailable` and
   `maxSurge` sane; readiness gates traffic.
3. **Will pods be killed mid-request?** `terminationGracePeriodSeconds`
   longer than the longest request plus load balancer drain; `preStop` sleep
   where the load balancer needs time to deregister; app handles SIGTERM.
   Long-lived requests (LLM streaming, websockets, batch) need far more than
   the 30 s default.
4. **Probes:** readiness and liveness differ; liveness checks only the
   process itself, never dependencies (a database blip must not restart every
   pod); `startupProbe` for slow starts such as model loading.
5. **Security:** non-root, no privilege escalation, capabilities dropped,
   seccomp `RuntimeDefault`, read-only root filesystem where possible, no
   host namespaces or hostPath, service account token not mounted unless
   needed, fits the namespace's Pod Security level.
6. **Supply chain and config:** image pinned by digest or immutable tag, from
   an allowed registry; no secrets in values, env or ConfigMaps; secrets come
   from the cluster's secret mechanism.
7. **Network and identity:** network policy present where the namespace is
   default-deny; cloud workload identity bound to a dedicated service account
   with a narrow role.
8. **Data path:** mesh injection or ambient enrollment as intended; streaming
   and long-lived connections survive the proxies (timeouts, buffering,
   draining); no extra L7 proxy on high-throughput paths that only need L4.

If the change raises a design question (a new namespace for untrusted code,
a new mesh feature, a GPU pool), switch to the design review for that part.

## 3. Report

```
Verdict: approve | approve with nits | changes requested | blocked
Rendered: <charts/overlays and environments rendered>

Blocking
1. [risk|convention] <kind>/<name> (<file>:<line> or values key) - what, why, fix
Non-blocking
2. [judgment] ...
Not checked
- e.g. prod values not rendered; no cluster access for quota
```

Separate convention findings (cite the conventions section), risks, and
your own judgment calls. Contested topics (CPU limits, guaranteed QoS for
everything) are judgment unless the conventions file decides them.

## Never

- Apply, scale, restart or edit anything in a cluster: review is read-only.
- Print Secret contents or decoded values: they would end up in logs and
  transcripts.
- Approve or comment on the PR unless the user asks for that action: it acts
  in the user's name.
