# Kubernetes design review: goals, criteria, evidence

For design questions: how a platform or workload should run on Kubernetes.
Ecosystems (Istio, Cilium, Linkerd and so on) are named where useful;
mechanisms and modes inside them appear only as examples, never as the
answer: they change every few releases, the goals and the ways to judge them
don't. Examples are illustrative, not a ranking, and new options appear. For each decision, enumerate the options that are **currently**
supported upstream and by the user's managed offering (read their docs, note
version and date), then judge them against the criteria below with the
user's own numbers.

## 1. Threat model first

Write down before choosing any control:
- Who can deploy to the cluster and who can reach its API.
- What runs untrusted input or code (agents, user scripts, plugins,
  generated code) and on whose behalf.
- What a compromised workload could reach: its node, neighbouring
  workloads, cloud metadata and cloud APIs through its identity, secrets, the
  control plane, the internet.
- The tenancy model and whether it is a real boundary for the threat:
  shared namespaces, dedicated nodes, dedicated clusters or accounts.

## 2. Security goals and how to judge controls

Controls are named below as examples. A new paradigm (a new isolation
technology, identity scheme or policy model) is judged by the same goals and
evidence, not by its novelty or its name.

| Goal | What good looks like | Evidence to ask for |
|---|---|---|
| Only compliant workloads are admitted | Baseline pod security enforced per namespace, stricter where untrusted code runs; organisation rules expressed as tested policy-as-code (e.g. Kyverno, Gatekeeper/OPA, CEL admission policies); rollout through warn/audit before enforce | Policy set, test suite, audit results, exceptions list with owners |
| A compromised container doesn't own the node | Isolation strength matches the threat: plain containers for trusted code, a sandboxed runtime (e.g. gVisor, Kata, microVMs) and dedicated nodes for hostile code; no host namespaces, privileged mode or host paths | Runtime per workload class, node pool separation, escape-path analysis, overhead measured (syscall-heavy workloads, start-up time, memory) |
| Workloads hold only the identity they need | One identity per workload, short-lived federated credentials, narrow cloud roles, no long-lived keys, API tokens only where used | Identity mapping table, role definitions, token lifetimes |
| Least privilege in the cluster API | Namespace-scoped roles, no wildcards, audited break-glass; the ability to create pods in privileged namespaces is treated as node access | RBAC review output, who-can queries |
| Traffic is segmented | Default deny between workloads, explicit allow; egress for untrusted workloads through an inspectable path; name-based egress rules only if the network layer supports them | Policy coverage per namespace, egress paths, tests that blocked flows are blocked |
| Service-to-service traffic is authenticated and encrypted | Workload identity on every hop, encryption in transit, authorization by identity at the level needed (L4 vs L7) | Where identity is asserted and checked; certificate lifetime and rotation |
| Only trusted artefacts run | Images from allowed registries, pinned by immutable reference, signatures verified at admission (e.g. Sigstore/cosign), vulnerability and SBOM checks | Admission verification config, exceptions, scan gates |
| Secrets stay secret | External secret store, encryption at rest with managed keys, minimal exposure inside pods, rotation tested | Delivery path, who can read, rotation drill |
| Attacks get noticed | Audit logs retained and alerted; runtime behaviour detection where untrusted code runs (e.g. Falco, Tetragon); an owner who responds | Alert rules, response runbook, last drill |

## 3. Data plane decisions: service routing and service mesh

Treat these as choices among **mechanism classes**, judged by criteria, not
by brand:

Service-to-service routing (how a Service address becomes a backend):
mechanisms range from sequential rule lists (e.g. kube-proxy iptables mode),
to kernel hash-based load balancing (e.g. IPVS mode), to set/map-based packet
filtering (e.g. nftables mode), to programmable in-kernel datapaths that
bypass the classic path (e.g. eBPF-based replacements such as Cilium's).
Lifecycle matters as much as speed: for example, a mode that once beat rule
lists at scale can be deprecated upstream later, so check its status.

Service mesh (how identity, encryption and L7 policy are added): no mesh;
a proxy per workload (e.g. sidecar mode in Istio or Linkerd); a layered model
with a light per-node L4 component and L7 proxies only where needed (e.g.
Istio ambient with ztunnel and waypoints); in-kernel L3/L4 with shared
per-node L7 proxies (e.g. Cilium's mesh).

Criteria for both:

| Criterion | Question | How to measure |
|---|---|---|
| Upstream lifecycle | Is the option actively supported, deprecated or scheduled for removal in the versions you will run during its life? | Upstream release notes and deprecation notices, managed offering docs (cite version, date) |
| Semantic completeness | Does it implement all the Service / policy behaviour your workloads rely on (session affinity, traffic policies, dual stack, topology hints)? | Conformance results, documented gaps |
| Scale behaviour | How do lookup cost, update latency and memory grow with services x endpoints and churn? | Synthetic test at 2x your projected services/endpoints and churn rate |
| Per-request overhead | Added p50/p99 latency and CPU per request, per hop | Load test at your request sizes, rates and connection patterns, kernel and user CPU both counted |
| Per-workload overhead | Memory/CPU per pod and per node at idle and under load | Resource metrics at idle and at peak |
| Control-plane load | Agent count, API server load and convergence time under churn | Churn test: pods/s, endpoint updates/s, time to converge |
| Long-lived connections | Behaviour for streaming responses, gRPC, websockets: buffering, idle timeouts, draining on rollout | Soak test with your longest streams through a rollout |
| Failure mode | What happens to existing and new traffic if the data-plane agent or control plane is down? | Fault injection |
| Operability | Upgrade path, debugging and observability tools, team expertise, kernel or node OS requirements | Upgrade rehearsal, on-call review |
| Managed offering fit | Which options the cloud provider supports or fixes for you | Provider docs |

Benchmark literacy: benchmarks published by a project or vendor about its
own option are claims (for example, a mesh project's scale test that counts
only user-space CPU). Check what was measured (user-space only vs kernel
too), which non-default features were enabled, scale and payload, and
whether it matches your traffic. Decide on your own measurements.

## 4. Performance goals for AI workloads

- **Streaming LLM traffic** passes every proxy without buffering; idle and
  stream timeouts exceed the longest generation; connections drain on
  rollout instead of being cut.
- **Model servers** start within an acceptable time: model artefacts cached
  or pre-loaded, start-up checks that cover loading, accelerator topology
  respected for multi-accelerator models.
- **Egress to external model APIs** scales: address translation port
  capacity and per-address provider limits checked at peak concurrency;
  connections reused.
- **No L7 proxying on high-throughput paths** that only need L4 identity and
  encryption, unless L7 policy is required.

## 5. Capacity, scheduling and cost goals

- Requests reflect measured usage; node shapes match pod shapes; bin-packing
  vs spread chosen deliberately per workload.
- The autoscaling chain (workload autoscaler -> node provisioning) scales up
  faster than the traffic ramp; measure scale-up latency end to end.
- Interruptible capacity only for workloads that tolerate it, with
  disruption budgets and graceful shutdown.
- Critical services protected from preemption.

## 6. Reliability goals

- Survive the loss of a zone and of any single node.
- Upgrades of control plane, nodes, network layer and mesh rehearsed, in a
  known order, without breaking disruption budgets.
- Each platform dependency (DNS, network agent, mesh control plane,
  admission webhooks) has a known failure mode and a tested fallback; webhook
  failure policy chosen on purpose.

## Output for a design review

```
Context: <clusters, tenancy, workload classes, scale numbers>
Threat model: <untrusted actors and code, blast radius>
Options considered (current as of <date>, sources: <docs>)
Recommendation: <option class and the specific option> - meets goals <...> - trade-offs <...>
Measurements required before committing: <test, metric, pass threshold>
Risks and open questions
```

A specific product or mode may appear in the recommendation for this user
and date, with its source. It must not appear in the skill as a standing
answer.
