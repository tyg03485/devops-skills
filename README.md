# devops-skills

Agent skills for DevOps and AI infrastructure engineers: change and review
Terraform in layered multi-repo estates on GCP, AWS and Azure; write and
review RFCs for multi-tenant LLM, agent and user-code platforms; and
investigate AI infrastructure incidents strictly read-only.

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
| [`readonly-guard`](skills/readonly-guard/SKILL.md) | Claude Code only: a hook that blocks mutating shell commands for the rest of the session |

Bundled helper scripts (Python 3.9+, standard library only):
`plan_risk.py` (deletes, replaces and authoritative IAM in a plan),
`cidr_check.py` (overlaps and out-of-plan ranges),
`readonly_guard.py` (the allowlist behind `readonly-guard`).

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

## Configure: your conventions stay private

This repo holds methods and checklists only. Your organisation's naming
rules, IP plan, repo and layer layout, endpoints and contexts never belong
in it. The skills read them from private files, first found wins:

| File | Used by | Looked up in |
|---|---|---|
| `infra-conventions.md` | `iac-change`, `iac-review` | `.agents/infra-conventions.md` in the current repo or a parent, then `${DEVOPS_SKILLS_CONFIG:-~/.config/devops-skills}/` |
| `investigation.md` | `ai-infra-investigate` | `.agents/investigation.md` in the current repo or a parent, then `${DEVOPS_SKILLS_CONFIG:-~/.config/devops-skills}/` |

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
- "LLM gateway 429s since 14:10 SGT on two models, find out why, read-only" -> `ai-infra-investigate` (+ `readonly-guard` in Claude Code)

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
make sync    # copy tools/*.py into the skills that bundle them
make check   # unit tests, skill validation, sync check, leak check
```

## Credits

Patterns that shaped these skills, not copied text:
the phase discipline "discover before you query, hypothesise before you
correlate, confirm before you conclude" from VictoriaMetrics'
`investigating-with-observability` skill; the fixed hypothesis / evidence /
confidence report and "empty results are not evidence" rule from Elastic's
`k8s-investigation` skill; DO/DON'T and decision-table style from
`antonbabenko/terraform-skill`.

## License

[Apache-2.0](LICENSE)
