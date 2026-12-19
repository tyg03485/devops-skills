# devops-skills

Agent skills for DevOps, SRE and AI infrastructure engineers: change and
review Terraform in layered multi-repo estates on GCP, AWS and Azure; review
Kubernetes workloads; write and review RFCs for multi-tenant LLM, agent and
user-code platforms; investigate AI infrastructure incidents strictly
read-only and write the postmortem; and review LLM spend.

Every skill is a plain `SKILL.md` folder (the open Agent Skills format), so
the same files work in Claude Code, Codex and the Zed Agent, and in
orchestrators that run those agents (for example Orca).

| Skill | Use it to |
|---|---|
| [`infra-conventions-discover`](skills/infra-conventions-discover/SKILL.md) | Collect scattered naming, IP plan, layer and legacy-vs-standard rules from your repos into one private conventions file, with a source for every rule |
| [`iac-change`](skills/iac-change/SKILL.md) | Make a Terraform change in the owning layer and the standard structure, check names and CIDRs, stop at a reviewed plan |
| [`iac-review`](skills/iac-review/SKILL.md) | Review a diff or PR plus its plan: placement, single state owner, blast radius, IAM, network, conventions |
| [`platform-rfc-write`](skills/platform-rfc-write/SKILL.md) | Draft an RFC for a multi-tenant LLM / agent / sandbox platform, hard questions first |
| [`platform-rfc-review`](skills/platform-rfc-review/SKILL.md) | Pressure-test a design: identity chain and authz, untrusted code, atomicity, HA, cost, privacy |
| [`ai-infra-investigate`](skills/ai-infra-investigate/SKILL.md) | Root-cause LLM gateway, model serving and LLM observability problems on Kubernetes, read-only, across metrics, logs and cluster state |
| [`k8s-workload-review`](skills/k8s-workload-review/SKILL.md) | Review a workload change (manifests, Helm, Kustomize), a go-live readiness check, or a platform design: security and isolation, mesh and kube-proxy choices, data-plane performance, AI workloads, availability, resources |
| [`llm-cost-review`](skills/llm-cost-review/SKILL.md) | Profile LLM usage into workload classes, scan the current model market (dated, every run), pick a scenario per class, and propose gateway config changes (routing, fallbacks, retries, caching, budgets) with savings and an eval plan |
| [`postmortem-write`](skills/postmortem-write/SKILL.md) | Turn a resolved incident into a blameless postmortem with timeline, causes and action items |
| [`readonly-guard`](skills/readonly-guard/SKILL.md) | Claude Code only: a hook that blocks mutating shell commands for the rest of the session |

Bundled helper scripts (Python 3.9+, standard library only):
`plan_risk.py` (deletes, replaces and authoritative IAM in a plan),
`cidr_check.py` (overlaps and out-of-plan ranges),
`readonly_guard.py` (the allowlist behind `readonly-guard`),
`cost_breakdown.py` (LLM spend Pareto, waste and model-swap estimates from a CSV export).

## Install

### One prompt, any harness

Paste this into Claude Code, Codex or the Zed Agent:

```text
Install the agent skills from https://github.com/tyg03485/devops-skills:
clone it to ~/.local/share/devops-skills (or run git pull there if it already exists),
read its README, run ./install.sh from that folder, then tell me which skills were
installed for you and whether I need to restart this session. Change nothing else.
```

`install.sh` symlinks each skill into the folders the harnesses read, so a
later `git pull` updates every harness at once. It never overwrites a folder
it didn't create; `./install.sh --uninstall` removes only what it added.

### Per harness

| Harness | Reads skills from | Install |
|---|---|---|
| Claude Code | `~/.claude/skills/`, project `.claude/skills/`, plugins | `./install.sh --claude-only`, or as a plugin (below) |
| Codex (CLI, IDE) | `~/.agents/skills/`, repo `.agents/skills/` | `./install.sh --agents-only` |
| Zed Agent | `~/.agents/skills/`, project `.agents/skills/` | `./install.sh --agents-only` |
| Orca and similar orchestrators | whatever the agent they run reads | install for Claude Code and/or Codex |

Claude Code plugin (skills are then namespaced, for example `/devops-skills:iac-review`):

```bash
claude plugin marketplace add tyg03485/devops-skills
claude plugin install devops-skills@devops-skills
```

Other installers: `npx skills add tyg03485/devops-skills` (the open `skills` CLI)
copies the skills into the agents it detects; copies don't update on
`git pull`.

Notes:
- When Zed runs Claude Code or Codex as an external agent, that agent's own
  skill folders apply, not Zed's.
- `readonly-guard` uses Claude Code hooks, so `install.sh` links it only for
  Claude Code. In Codex and Zed, rely on read-only credentials and the
  harness's approval mode instead.

## Designed to age well

Skills describe goals, criteria and how to gather evidence, not which
mechanism to pick. Ecosystems are named; mechanisms inside them appear only
as examples, and security mechanisms are judged by stated properties, so new
options and paradigms can be weighed the same way. Each run enumerates the
options that exist then, reads current docs and judges them with your
measurements; `llm-cost-review`
rebuilds a dated model-market snapshot every run. Concrete product notes
(config keys, query syntax, cloud quirks) live in `references/adapters/`
files that carry a date and a "verify before use" notice.

## Configure: your conventions stay private

This repo holds methods and checklists only. Your organisation's naming
rules, IP plan, repo and layer layout, endpoints and contexts never belong
in it. The skills read them from private files, first found wins:

| File | Used by | Looked up in |
|---|---|---|
| `infra-conventions.md` | `iac-change`, `iac-review`, `k8s-workload-review` | `.agents/infra-conventions.md` in the current repo or a parent, then `${DEVOPS_SKILLS_CONFIG:-~/.config/devops-skills}/` |
| `investigation.md` | `ai-infra-investigate`, `llm-cost-review` | `.agents/investigation.md` in the current repo or a parent, then `${DEVOPS_SKILLS_CONFIG:-~/.config/devops-skills}/` |

Getting started:

1. Ask your agent: *"Run infra-conventions-discover on ~/src/infra-\* and
   write the result to ~/.config/devops-skills/infra-conventions.md"*. Review
   what it finds; open questions are listed at the end. A team can commit the
   reviewed file as `.agents/infra-conventions.md` in a private platform repo.
2. Copy [`config/investigation.example.md`](config/investigation.example.md)
   to `~/.config/devops-skills/investigation.md` and fill in your
   environments, endpoints and read-only contexts.

The template for the conventions file is
[`skills/infra-conventions-discover/references/conventions-template.md`](skills/infra-conventions-discover/references/conventions-template.md).

## Use

Skills trigger on their own when a request matches; you can also name them.

- "Add a /22 subnet for the batch node pool in staging, us-east" -> `iac-change`
- "Review my branch against main in the network repo; plan is in plan.json" -> `iac-review`
- "Draft an RFC for a tool gateway that injects users' SaaS tokens into agent sandboxes" -> `platform-rfc-write`
- "Poke holes in rfcs/0003-quota-service.md" -> `platform-rfc-review`
- "LLM gateway 429s since 14:10 UTC on two models, find out why, read-only" -> `ai-infra-investigate` (+ `readonly-guard` in Claude Code)
- "Write the postmortem for yesterday's gateway outage from this investigation" -> `postmortem-write`
- "Review the Helm values change for the model server in this PR" -> `k8s-workload-review`
- "Which service-mesh model and service-routing data plane fit our agent sandbox clusters?" -> `k8s-workload-review` (design review)
- "Why did LLM spend jump last week, which models should we route to now, and what should change in the gateway config?" -> `llm-cost-review`

## Safety model

- The Terraform skills stop at a plan. They never run `apply`, `destroy`,
  `import` or state surgery against real state.
- `ai-infra-investigate` is read-only by instruction, `readonly-guard` adds a
  command allowlist in Claude Code, and the only real guarantee is a
  read-only credential (a viewer kube context, a viewer cloud role). Use one.
- Skills don't print secrets and redact tokens they come across.

## Works well with

These cover general practice; this repo covers layered estates, design
review and investigation method. Install them from their own repos and
check their licenses:

- [hashicorp/agent-skills](https://github.com/hashicorp/agent-skills): Terraform style guide and more (MPL-2.0)
- [antonbabenko/terraform-skill](https://github.com/antonbabenko/terraform-skill): Terraform and OpenTofu testing, modules, CI (Apache-2.0)
- [VictoriaMetrics/skills](https://github.com/victoriametrics/skills): MetricsQL and LogsQL query skills (license: check the repo)

## Contributing

Read [AGENTS.md](AGENTS.md). Before a pull request:

```bash
make sync    # copy tools/*.py and shared adapters into the skills that bundle them
make check   # unit tests, skill validation, sync check, leak check
```

Trigger evaluation queries live in [`evals/`](evals/README.md). Note that
`readonly-guard` uses the Claude Code-only `hooks` frontmatter key, which
generic Agent Skills validators reject; our own `make validate` allows it for
skills marked `harness: claude-code`.

## Credits

Patterns from other open-source skills shaped these, rewritten in our own
words; see [NOTICE](NOTICE) for what came from where and under which
license. In short: VictoriaMetrics and Elastic agent skills (investigation
method, confidence, signal hierarchy), nik-kale/sre-skills (readiness,
runbooks, severity), antonbabenko/terraform-skill (Terraform change safety),
Anthropic's skill-creator (descriptions and trigger evals); ideas only from
HashiCorp agent-skills and others listed in NOTICE.

## License

[Apache-2.0](LICENSE)
