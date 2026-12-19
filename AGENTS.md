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
