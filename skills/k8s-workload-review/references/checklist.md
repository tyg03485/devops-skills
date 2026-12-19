# Kubernetes workload change checklist

Each item is a goal. Check it in whatever form the current Kubernetes API
and the cluster's add-ons express it. Tick only what the change touches.
"C" = check against the conventions file.

## A. Resources and scheduling
- [ ] Every container (including init and helper containers) declares what it
      needs: CPU and memory requests.
- [ ] Memory is bounded so one container can't exhaust the node.
- [ ] CPU bounding follows the conventions file; without one, treat
      "bound vs unbounded CPU" as a judgment call and say what each risks
      (throttling under bursts vs noisy neighbours).
- [ ] Requests come from observed usage for existing workloads (p95 or max
      working set and CPU, plus the CPU throttling ratio; averages hide
      bursts), or from a stated basis for new ones.
- [ ] Placement rules (selectors, affinities, tolerations) target capacity
      that actually exists (C).
- [ ] Accelerator workloads request the accelerator resource, land on the
      matching node pool, and don't share devices unless sharing is configured.
- [ ] Namespace quotas and defaults allow the new total.
- [ ] Critical workloads have an explicit scheduling priority (C).

## A2. Cluster-wide hazards a workload change can introduce
- [ ] A new priority class marked as the cluster default, or a high priority
      on a large workload, which can trigger preemption storms.
- [ ] An admission webhook whose failure policy blocks requests while its own
      pods can be unavailable (it can block the whole cluster, itself included).
- [ ] Scheduled jobs whose finished-job history or concurrency piles up against
      quota.
- [ ] DNS search-domain expansion multiplying lookups for workloads with
      heavy external egress (gateways calling model providers).
- [ ] Stateful workloads that need fencing so two instances never write the
      same data during failover.

## B. Availability and rollout
- [ ] Serving workloads keep at least two replicas at all times, including
      under autoscaling minimums.
- [ ] A disruption budget exists and allows at least one voluntary disruption,
      so node drains and upgrades can proceed.
- [ ] Autoscaling: the minimum is compatible with the disruption budget; the
      scaling signal matches the bottleneck (CPU for CPU-bound work; queue
      depth or in-flight requests for I/O-bound proxies); the maximum fits
      quota and downstream limits (database connections = replicas x pool).
- [ ] Replicas spread across zones and nodes.
- [ ] The rollout strategy keeps serving capacity during updates; surge fits
      quota and nodes.
- [ ] Stateful workloads: ordering, update strategy and storage retention are
      intentional.
- [ ] Data or schema migrations run before the new version serves and are
      compatible with the old version still running.

## C. Health checks and shutdown
- [ ] A readiness check gates traffic on "can serve".
- [ ] A liveness check tests only the process itself, never its dependencies,
      with thresholds that tolerate pauses and load.
- [ ] Slow starts (warm-up, model loading) have a start-up check so liveness
      doesn't kill a pod that is still starting.
- [ ] The shutdown grace period exceeds the longest in-flight request plus
      traffic-drain time; long-lived streams often need minutes.
- [ ] Traffic stops arriving before the process stops accepting it (a delay
      before shutdown where load balancers deregister slowly).
- [ ] Every proxy and load balancer on the path allows the longest request
      (idle timeouts cut streams).

## D. Security (C for the namespace's pod security level)
- [ ] Runs as a non-root user.
- [ ] Cannot escalate privileges; drops all Linux capabilities it doesn't need.
- [ ] Uses the runtime's default syscall filtering profile or stricter.
- [ ] Root filesystem read-only where the app allows, with explicit scratch
      volumes.
- [ ] No privileged mode, host network/PID/IPC namespaces or host paths,
      except node agents the conventions allow.
- [ ] Mounts a cluster API token only if it calls the cluster API.
- [ ] Has its own service account; any cluster permissions are namespaced,
      minimal, with no wildcards.
- [ ] Untrusted or user-supplied code runs with the stronger isolation the
      platform offers (e.g. a gVisor or Kata RuntimeClass), on dedicated nodes.

## E. Images, config and secrets
- [ ] Image referenced immutably (digest or immutable version tag), never a
      moving tag.
- [ ] Registry allowed (C); image scanned and, where the platform verifies
      signatures, signed.
- [ ] Pull policy consistent with the tag strategy.
- [ ] No secrets in values files, environment literals, config objects or
      annotations.
- [ ] Secrets arrive through the platform's secret delivery mechanism (e.g.
      External Secrets, a CSI secret store) and are never logged.
- [ ] Config changes that need a restart trigger one.

## F. Networking and identity
- [ ] Ingress to the workload limited to the callers that need it; egress
      limited where the namespace is default-deny (C).
- [ ] Service ports and target ports match the container.
- [ ] External exposure: TLS, hostnames and paths correct; ingress class or
      gateway allowed (C).
- [ ] Cloud identity bound to this workload's own service account with a
      least-privilege role.
- [ ] Mesh enrolment (or its absence, e.g. Istio sidecar injection or ambient
      labels) is intentional and matches the identity and encryption needed.

## G. Observability and operations
- [ ] Metrics exposed and scraped the way the platform expects (C).
- [ ] Structured logs to standard output; log level configurable.
- [ ] Required labels and annotations present: app, version, owner, cost
      centre (C).
- [ ] Alerts and dashboards updated if the change alters what the service
      exposes.

## H. AI workloads (LLM gateways, model servers)
- [ ] Timeouts ordered deliberately from client to upstream provider; grace
      period covers the longest streamed response.
- [ ] Autoscaling on in-flight requests or queue depth for proxies.
- [ ] Model servers: start-up check covers artefact download and load;
      artefacts cached or pre-loaded to avoid cold-start storms; accelerator
      memory headroom left.
- [ ] Database and cache connection limits hold at the autoscaling maximum.
- [ ] Provider API credentials come from the secret mechanism, separate per
      environment.
