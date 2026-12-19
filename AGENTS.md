# AGENTS.md

Rules for coding agents and humans changing this repo.

## What lives here
- `skills/<name>/SKILL.md` plus optional `references/` and `scripts/`. One
  skill per folder, folder name == `name` in the frontmatter.
- `tools/`: the single source of the helper scripts, plus repo tooling.
  `make sync` copies scripts into the skills that bundle them, because
  installers copy one skill folder at a time.
- `tests/`: unit tests for the scripts. `config/`: example private files.

## Keep it generic and public-safe
- No employer, client, team, product or internal system names. No real
  hostnames, project/account/subscription IDs, CIDRs from a real estate, repo
  names, people, tokens or keys. Use `example.com`, `<placeholder>` and RFC 5737
  or obviously fake private ranges in examples.
- Organisation-specific rules belong in the user's private conventions or
  investigation file, never in a skill. A skill describes the method and
  where to read the private file.
- Put your own deny-list regexes in `.leakcheck.local` (gitignored) and run
  `make leaks` before every push.

## Write goals, not answers
- A skill states goals, criteria, evidence and method, so it stays valid as
  tools, modes and versions change. Never present a mechanism or version as
  the standing answer.
- Ecosystem names (Kubernetes, Terraform, Istio, Cilium, LiteLLM, OAuth 2.0
  and the like) may be used freely. Mechanisms and modes inside them (for
  example kube-proxy iptables / IPVS / nftables modes, eBPF datapaths, a
  gateway's routing-strategy names) appear only as examples, in a paragraph or
  list item that says "e.g.", "for example" or "such as", never as a ranking.
- Security mechanisms are judged by stated properties (verified identity per
  hop, traceable delegation, scoping, holder binding, revocation lag, fail
  closed, auditability, blast radius) so new paradigms can be weighed the same
  way.
- The skill tells the agent to enumerate the options that exist **now**,
  read current docs (cite version and date) and judge them by the criteria,
  with the user's own measurements.
- Version-specific facts, config keys and query syntax go in
  `references/adapters/*.md`, which start with the dated "Adapter:" notice
  and are always "verify before use". Scripts may hold concrete patterns;
  keep them in sync with the matching adapter.
- `make validate` fails if a skill body or a non-adapter reference names a
  term from `tools/concept_terms.txt` outside an example context. Add new
  mechanism names there.

## Skill format (portable across Claude Code, Codex, Zed)
- Frontmatter keys: `name`, `description`, `license`, `metadata`, and only if
  needed `compatibility`, `allowed-tools`. Claude Code-only keys (`hooks`)
  are allowed only on skills with `metadata.harness: claude-code`, and
  `install.sh` must not link those into `~/.agents/skills`.
- `description` <= 1024 characters: what it does, when to use it, when not to.
- Body <= 500 lines. Move detail into `references/` one level deep and say in
  the body when to read each file.
- Scripts: Python 3.9+, standard library only, `--help` works, exit codes
  documented, no network calls, no writes outside paths the user passes.
- Every path a body mentions (`references/...`, `scripts/...`) must exist;
  `make validate` checks it.

## Behaviour every skill keeps
- Read-only by default against real infrastructure. Changing skills stop at
  a plan or a draft for a human.
- Never print or store secrets; redact tokens in quoted output.
- Separate verified facts from assumptions in what the skill produces.

## Credit and licenses
- Reuse ideas from other skills with credit in README "Credits". Copy text
  only from compatible licenses (Apache-2.0, MIT) and keep their notices;
  don't copy MPL or unlicensed text into this repo.

## Before a pull request
`make sync && make check` must pass.
