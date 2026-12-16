# Setup mode

Setup creates `_autofixer/` for a repository, or refreshes an existing one. Unlike runs and fixes, setup is interactive: it asks the user what discovery can't answer, and it asks before the expensive scan. Everything it writes is for agents, not people ("Format rules" below).

Read: `references/sematext.md`, `references/formats.md`, and the templates in `assets/templates/`.


## 1. Integrations

| Integration | Need | When missing |
|---|---|---|
| Sematext MCP | Required | Offer to connect it (`references/sematext.md`, Connecting the MCP server), then continue when invoked again after the restart. |
| Issue tracker (JIRA or another provider) | Optional | Tickets become Markdown files in `_autofixer/tickets/`. |
| Code host (GitHub through its MCP or `gh`, or another) | Optional | Fix mode stops at a local branch, with the PR description in the ticket. |

Check each one by calling it: `list_apps` for Sematext, a cheap read for the tracker and the code host. Tell the user what you found, and what each missing optional integration costs them.


## 2. Discovery

Cheap, and done before any question. Save what it finds in `_autofixer/local/setup-notes.md`, so an interrupted setup can resume.

**Telemetry**, through the Sematext MCP:

- `list_apps`: every App with its type, retention and last data.
- For each Logs App:
  - Fields: `describe_log_fields` over 7 days, once on all lines and once scoped to the error filter, since the fields error lines carry are rare among all lines. Take the severity field, the field naming the service (often `kubernetes.pod_labels.app`, `container.name` or `service.name`) with its exact-match sub-field, the statement fields and the cause fields (`references/sematext.md`, Logs).
  - Severity: count `level:*` and `severity:*` over 24h in one `search_logs` call.
  - Services seen: one `search_logs` terms aggregation on the exact service field over 7 days, with the error count per service, to match against the services found in the code (below).
- For each Traces App: the Service Health table of `get_traces_overview` over 24h.
- `get_network_map`, if Infra Apps have Network Map: the live connections between services.
- `list_events` over 7 days: which event types exist, deployments above all.
- `list_synthetics_monitors`: which monitors check this product's endpoints.

**Code**, lightly (file names and build files, not sources):

- deployable units: main packages, Dockerfiles, Helm charts, compose files, build modules
- build and test commands: Makefiles, package scripts, build tool settings
- existing agent docs: `AGENTS.md`, `CLAUDE.md`, READMEs, docs directories
- deployment configs, if a repository holds them


## 3. Interview

Ask only what discovery can't answer, one question at a time, each with a proposed answer:

1. **Scope**: which repositories and which Sematext Apps belong to this product. Propose the Apps whose services match the code.
2. **Tracker**: project, issue type, parent (an epic, or none), assignee, whether tickets should go to each service's owners instead (optional, proposed in step 5), labels, estimates, the transition once a PR is open, and the transitions that close a ticket as Won't Fix and reopen it.
3. **Conventions**: ticket key pattern, title prefix, branch, commit and PR patterns. Propose them from `git log --format=%s -50` and `git branch -r --sort=-committerdate | head -30`.
4. **Autonomy**: for runs, report only or file tickets; for fixes, branch only, commit, or open a PR. Propose the most the integrations allow.
5. **Policies and watchlist**: "Is there anything AF must always report, or must never touch?"

Answers that differ per developer (assignee, branch prefix, PR assignee, which MCP server reaches which account) go into `_autofixer/local/user.md`, never into `Instructions.md`, which refers to them as `{user.<key>}` (`references/formats.md`, Per-user settings).


## 4. Scan confirmation

Writing `repo-docs/` needs a full read of the code. Before starting it:

- Estimate the size of what you would read: `git ls-files <dirs> | xargs wc -c | tail -1`. Bytes divided by 4 is an upper bound in tokens.
- Tell the user plainly: "To write the architecture docs I need to read <repositories and directories>, about <N> files. That is a full scan and will use a lot of tokens, up to roughly <T>. These documents will serve as a reference for me in the future, so that I don't have to go through the codebase every time in order to understand how things work. Should I go ahead, or skip the docs for now?"
- Wait for the answer. Without docs AF still runs, but every investigation pays for its own code search.


## 5. Scan and join

- Read entry points, configuration, HTTP clients and routes, queue and topic configuration, database migrations and deployment manifests. Skip tests, generated code and vendored dependencies.
- Build the services table (service, code, runs in prod, telemetry) and the edges table (`From | To | Via | Carries`, one row per edge). Edges come from the code (clients, topic configs, migrations), the deployment config (service URLs) and the runtime (Network Map connections, service hops in a few sampled traces). Note an edge seen only in code (possibly dead) or only at runtime (an undocumented call).
- Match every service seen in telemetry to its code. Ask the user about telemetry with no code (another repository, or a third party). Flag code with no telemetry (not deployed, or not instrumented).
- Group services into lanes, one per significant service or tightly coupled group. Use the 7-day error counts, so a noisy service never shares a lane with quiet ones; small, quiet services can share one.
- If the user wants tickets to go to service owners, propose each service's owners, a lane at a time. Start from an ownership list the team already keeps (CODEOWNERS, a wiki page), if any. Otherwise take the people with the most commits on the service's code over the last 12 months, leaving out merges and the commits of AF fixes (their commit pattern): one sweeping refactor makes the last author meaningless, and AF's fixes cut across every lane. Confirm them with the user and look up each name's tracker account (`references/formats.md`, Owners).


## 6. Generate

From the templates in `assets/templates/`, following the format rules below:

- `_autofixer/Instructions.md`: the interview's answers, with the Owners table only if the user wants owners.
- `_autofixer/Sources.md`: every App with its role (Detect, Enrich or Not used), its severity, service, statement and cause fields, and its survey filter.
- `_autofixer/repo-docs/Overview.md`, and one area doc per lane or group of lanes. Where a maintained doc already exists, point to it instead of copying it.
- `_autofixer/lanes/<lane>.md`: the scope header (its Owners line only with owners), empty sections, and Notes seeded with what discovery learned.
- `_autofixer/.gitignore`, copied from `assets/templates/gitignore`, and `_autofixer/local/` with this developer's `user.md`, from `assets/templates/user.md`.


## 7. Check

- Every path in the generated files exists.
- Every lane filter matches something in the last 24 hours.
- Every edge has both ends in the services table, or is marked external.
- A dry census: each lane's residual over 7 days, so the user sees what the first run will face.
- A gap report from `references/sematext.md` (What AF needs from the account): what is missing and how to ship it. No Traces App means no slow endpoints; no deployment events means no narrowing a regression to one deploy.

Then tell the user which files to commit (everything under `_autofixer/` except `local/`) and how to start a run.


## Refresh

On "refresh Autofixer", or when the layer's skill version is older than this skill's:

- Rerun discovery and compare it with the layer: new services without a lane, lane filters that match nothing, docs pointing at code that moved, edges that no longer exist, and, with Owners, services without an entry and names whose tracker account no longer resolves.
- Migrate an older layer to the current formats (`references/formats.md`), and ask for any Integrations value the template has and the layer lacks.
- Propose each change and apply it once the user agrees. Never delete a classification (Noise, Rejected, Known issues, Ticketed).
- In every doc the refresh checked, set `Document updated for skill version` to this skill's version and `Last modified at` to today, even when nothing else in it changed.


## Format rules

Everything in `_autofixer/` is written for agents.

- Keep only facts that are expensive to derive: which service really serves a path, cross-service flows and contracts, intentional behaviour that looks like a bug, where telemetry lands, how to test. Skip anything grep finds in seconds, such as file inventories or route lists.
- Use fixed shapes that an agent can scan or grep: tables and `key: value` bullets.
- Point at code (`path`, `path:symbol`) instead of copying it.
- Give each fact one home: code behaviour in the area doc's Gotchas, observability facts in lane Notes.
- Start `Instructions.md`, `Sources.md`, `Overview.md` and each area doc with the version and `Last modified at` lines (`references/formats.md`, The `_autofixer/` layer). Keep `Overview.md` under about 150 lines and each area doc under about 100.
