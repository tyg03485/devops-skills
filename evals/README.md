# Evals

`trigger/<skill>.json` holds trigger evaluation queries for each skill: phrasings
that should load it and near misses that belong to a sibling skill. Format:
`[{"query": "...", "should_trigger": true}, ...]`, as used by the description
optimisation loop in Anthropic's `skill-creator` skill.

Run them with an installed `skill-creator` (its scripts drive `claude -p`)
rather than copying its tooling here. Extend each file to about 20 queries
when you tune a description, and keep near misses genuinely close.

Placeholders only: no real hostnames, team names or data in queries.
