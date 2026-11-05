# Autofixer

Autofixer (AF) is an agent skill that finds and fixes bugs in your code using the production telemetry you already send to [Sematext Cloud](https://sematext.com/cloud/).

It works in three steps:

1. **Find** issues on its own, in your logs, traces and other observability data.
2. **Pinpoint** the root cause in your source code, using clues from that data.
3. **Fix** them: it files a ticket for each confirmed issue, with everything a fix needs, and fixes a ticket when you ask.

AF is plain Markdown in the [Agent Skills](https://agentskills.io) format, so it works with any coding agent that loads skills.


## What you need

- A Sematext Cloud account receiving your application's logs, and ideally its traces, synthetic monitor runs, infrastructure metrics and deployment events too.
- The hosted Sematext MCP server, connected to your agent. AF can set it up for you; the [installation guide](https://sematext.com/docs/mcp/getting-started/) has the details.
- A coding agent that loads Agent Skills and can run shell commands.
- Optionally, an issue tracker and a code host your agent can reach, such as JIRA and GitHub. Without them, AF writes tickets as Markdown files and leaves fixes on local branches.


## Install

Clone this repository into the directory your agent loads skills from, keeping the folder name `autofixer`. Update it later with `git pull`.


## Use

- **"Set up Autofixer"**, once per repository. AF checks its integrations, looks at your Sematext Apps and your code, asks a few questions, and writes `_autofixer/` into the repository. Writing the architecture docs takes a full scan of the code, which uses a lot of tokens, so AF tells you the estimated size and asks before it starts.
- **"Run Autofixer"** surveys the telemetry, investigates the candidates and files a ticket for each confirmed issue. Narrow it with "only lanes X and Y", "triage only" or "survey only". "Continue the AF run" resumes an interrupted run.
- **"Fix PROJ-123"** fixes one ticket in a session of its own: a failing test first, a review of the diff, then a PR.


## What AF writes into your repository

`_autofixer/` holds what AF knows about your repository:

- **Committed**, and shared with your team: the repository's AF instructions (conventions, autonomy, policies), the Sematext Apps it reads, architecture docs written for agents, and the lanes with every issue already classified or ticketed.
- **Personal**, in the gitignored `_autofixer/local/`: your own settings (`user.md`: your tracker account, branch prefix and the like), your shortlist of open candidates, and your run logs.

`_autofixer/Instructions.md` overrides the skill wherever the two conflict, so you can adapt AF to your team without editing the skill.


## Privacy and safety

- AF only reads observability data. It never acts on your Sematext account.
- Committed files never contain customer identifiers or credentials, and nothing AF writes ever contains a secret.
- Once their checks pass, runs and fixes don't stop for questions. Commits, pushes and PRs happen only as far as the autonomy you set allows.


## Contributing

Run `dev/check.sh` before submitting changes. It checks the skill's metadata against the Agent Skills spec, checks that every file the skill mentions exists, and catches anything specific to one organization or agent that slipped in.
