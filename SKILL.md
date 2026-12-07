---
name: autofixer
description: Finds and fixes bugs in your codebase using production observability data from Sematext Cloud. Use when the user asks to set up Autofixer for a repository, run Autofixer (an "AF run"), continue an interrupted run, fix a ticket Autofixer filed, or file a known issue it held back. Requires a Sematext Cloud account and the hosted Sematext MCP server.
compatibility: Needs the hosted Sematext MCP server, git, Python 3, and an agent that can read files and run shell commands. An issue tracker and a code host are optional.
metadata:
  version: "1.4.0"
---

# Autofixer

Autofixer (AF) reads production logs, traces and other telemetry from Sematext Cloud, finds defects in this repository's code, files a ticket for each confirmed one worth fixing, and fixes the issues. It works from the files in this repository's `_autofixer/` directory.

## Pick a mode

| The user asks to... | Mode | Read |
|---|---|---|
| set up AF, or `_autofixer/` doesn't exist | setup | `references/setup.md`, `references/sematext.md`, `references/formats.md` |
| refresh AF's files for this repository | setup (refresh) | `references/setup.md`, `references/formats.md` |
| run AF, optionally scoped ("only lanes X and Y", "triage only", "survey only") | run | `references/run.md`, `references/formats.md` |
| continue an interrupted run | run (resume) | `references/run.md`, then the newest run log in `_autofixer/local/runs/` and its run folder |
| fix a ticket AF filed, e.g. "fix PROJ-123" | fix | `references/fix.md`, `references/formats.md` |
| file a known issue a run held back, e.g. "file the known issue <signature>" | file | `references/ticket.md` (Filing a known issue), `references/formats.md` |

Each reference names the other files its steps need. Don't read references your mode doesn't need.

## This repository's instructions

`_autofixer/Instructions.md` holds this repository's rules: its repos, tracker and code host, conventions, autonomy, policies, watchlist and style. **Where it conflicts with this skill, `_autofixer/Instructions.md` wins.** Values that differ per developer, written `{user.<key>}`, come from the personal `_autofixer/local/user.md`. `references/formats.md` describes every file in `_autofixer/`.

## Preflight, before every run, fix and filing

1. Call the Sematext MCP's `list_apps`. If the tool is missing, a run stops and offers setup (`references/setup.md`, Integrations); a fix continues from the ticket's Implementation notes, and a filing from the verdict.
2. Check that the tracker and code host named in `_autofixer/Instructions.md` respond. If one doesn't, stop and let the user know. If the user says it's OK and doesn't set one up, use the appropriate fallback from `references/formats.md` and say so in the report.
3. Read `_autofixer/local/user.md` (`references/formats.md`, Per-user settings). If it is missing, or lacks a key that `Instructions.md` references as `{user.<key>}`, fill in what you can discover (the tracker's current-user call, `@me` for a code host CLI), ask the user for the rest, and write the file.
4. Every repo listed in `_autofixer/Instructions.md` must be on its default branch, with no local changes outside `_autofixer/`. Fast-forward each to its remote. If one is on another branch or has other changes, stop and ask.
5. Compare the `Document updated for skill version` line in `_autofixer/Instructions.md` with `metadata.version` above. If the layer is older, suggest a refresh in the report. Also list the docs whose `Last modified at` is more than three months old, and suggest refreshing those.

## Ground rules

- Observability access is read-only. Never act on customer accounts.
- Never write a secret (API key, App token, password, webhook URL) into a file, ticket, PR or commit.
- Files committed under `_autofixer/` follow the identifier rule in `references/formats.md`.
- After preflight, runs and fixes don't ask questions. Anything that needs a human goes into the report.
- Write results to disk as you go, so every step can resume after a lost context or a usage limit.
- A run works through self-contained briefs: the census, a survey per lane, an investigation per candidate, and the filing. If you can delegate tasks to sub-agents, hand each brief to one, with up to `parallel_briefs` surveys or investigations in flight at once (`references/formats.md`, Per-user settings; 2 if unset); otherwise run them yourself, one after another.
- If you can also pick the model a sub-agent runs on, match it to the brief, unless `models` names others (`references/formats.md`, Per-user settings):
  - **Reasoning** briefs weigh evidence against code: surveys, investigations and fix mode's review. They run on your most capable model, at medium reasoning effort if your agent sets one.
  - **Routine** briefs follow fixed steps on what a reasoning brief already settled: the census and the filing. They run on a cheaper model one tier below the most capable, not the smallest, since filing must still copy a verdict faithfully.
