# Formats

The files AF reads and writes, and what goes in each. Paths are relative to the repository root.


## The `_autofixer/` layer

```
_autofixer/
  Instructions.md     repos, integrations, autonomy, policies, watchlist, style       committed
  Sources.md          Apps AF reads, roles (Detect, Enrich), fields, filters, quirks  committed
  repo-docs/          Overview.md (services, edges, build and test), one doc per area committed
  lanes/<lane>.md     scope, Noise, Rejected, Known issues, Ticketed, Notes           committed
  tickets/            Markdown tickets, only when no tracker is configured            committed
  .gitignore          local/
  local/                                                                              personal
    user.md           this developer's own values, referenced as {user.<key>}
    shortlist.md      candidates found or confirmed but not ticketed, all lanes
    runs/             one log per run (<run>.md), opening with a progress checklist, and a run folder (<run>/) with what its briefs returned
    setup-notes.md    discovery results, kept while setup is in progress
```

Committed files are shared with everyone working on the repository and follow the identifier rule below. `local/` stays on the developer's machine.

`Instructions.md`, `Sources.md` and every doc in `repo-docs/` open with two lines under the title:

```
Document updated for skill version: <x.y.z>
Last modified at: <Mon D YYYY>
```

The first is the skill version whose formats the doc follows; setup and refresh set it. The second is the date of the last change to the doc's content, such as `Aug 13 2026`; whoever changes the doc (setup, a run, a fix, a refresh) updates it. Nothing else records when, why or from which commit a doc changed.


## Per-user settings

`local/user.md` holds the values that differ per developer, so the committed files read the same for everyone. `Instructions.md` refers to one as `{user.<key>}`, e.g. a branch pattern `{user.branch_prefix}_PROJ-123_<description>`. One `key: value` line each:

- `name`: the developer's name
- `tracker_account`: the id the tracker assigns tickets to
- `code_host_account`: the handle PRs are assigned to (`@me` where the code host's CLI resolves the signed-in user)
- `branch_prefix`: the developer's prefix for branch names, e.g. initials
- `mcp_servers`: which configured MCP server reaches which Sematext account, when there is more than one
- `parallel_briefs`: how many briefs a run may have in flight at once when the agent can delegate. Optional, 2 if unset; preflight doesn't ask for it. Raise it only when the developer's usage limits have room to spare
- `models`: the model, and the reasoning effort where the agent sets one, for each tier of brief (`SKILL.md`, Ground rules), as `reasoning: <model>; routine: <model>`. Optional; preflight doesn't ask for it. Unset, each tier takes the default `SKILL.md` gives

`Instructions.md` may reference other keys too. Preflight asks for any that are missing.


## Lane files

A lane is one significant service, or a tightly coupled group, surveyed on its own so a noisy service can't bury a quiet one. Every file in `lanes/` runs.

Scope header, at the top of the file:

- `Services`: service names as they appear in telemetry
- `Code`: the directories that hold them
- `Docs`: the `repo-docs/` files to read
- `Logs`: the App (name and id) and the filter that selects this lane's lines, written ``filter: `<query>` ``, or `the whole App` for a lane that reads all of it; one filter serves all the lane's Apps, and the census script reads it from there
- `Traces`: service names in the Traces App, or "not instrumented"
- `Owners`: optional, who gets the tickets for each of the lane's services (Owners, below)

Then five sections, in this order:

- **Noise**: not a defect of this repository: infra the code already handles correctly, client behaviour, input the code correctly rejects, or a remedy already closed as Won't Fix for a reason that holds for good. A ticket closed for its value keeps a Ticketed entry with its revisit condition instead.
- **Rejected**: dropped as a candidate or after investigation, with a one-line reason and a `Revisit if:` condition (e.g. "recurs on a second day", "more than 100/7d").
- **Known issues**: real defects a run confirmed but held back instead of filing, because the fix would cost far more than it saves (`references/investigate.md`, Value). The user can still have one filed (`references/ticket.md`, Filing a known issue).
- **Ticketed**: has a ticket, filed by AF or by anyone else.
- **Notes**: what an agent working in the lane needs but can't get from grep or `git log`: data quirks, signature breakdowns, constraints across services or repos, test entry points. One line each, naming the file it concerns. Correct or delete a note the moment the code contradicts it. Intentional code behaviour belongs in the area doc's Gotchas, not here. Findings without a usable log Match also go here, dated: a Synthetics monitor failure traced to infra, or an expected condition flooding WARN.

Entry formats, where the date is the day the entry last changed:

- Noise: ``- <signature> | Match: `<fragment>` | 7d: <App> <count>[, <App> <count>] | <reason or evidence> | <YYYY-MM-DD>``
- Rejected: ``- <signature> | Match: `<fragment>` | <reason or evidence> | <YYYY-MM-DD> | Revisit if: <condition>``
- Known issues: ``- <signature> | Kind: <kind> | Match: `<fragment>` | Value: <frequency, blast radius, consequence, impact tier> | Cost: <class, and what makes it so> | <YYYY-MM-DD> | Revisit if: <condition>``
- Ticketed: ``- <KEY> - <signature> | Kind: <kind> | Match: `<fragment>` | <status> | <YYYY-MM-DD>``. The ticket holds the evidence, so the entry stays short. Once a fix is written, the status is `Done: <what the fix changes>`, never its review state or PR number: nobody edits a committed file again after the merge, so those go stale. A ticket closed as not worth fixing has `Won't Fix: <why, with the numbers>`, followed by `; revisit if <condition>` when its value was the reason. The tracker and the run log hold the PR. The key may be a broader ticket whose completion makes the signature stop (say how, e.g. "retired by the cutover"). When a fix has shipped, the status says whether it holds ("fix holds: 0 since <deploy>"), and the Match targets the post-fix line if the fix changed it.
- Any entry ends with `| See: <lane>` when another lane owns the code, or holds the ticket or known issue the entry copies (`references/survey.md`, Lookup). Ranking skips such entries.

A **signature** is a log message with ids, numbers, UUIDs, timestamps and hostnames normalized away. A **Match** is a fragment in the Sematext Logs query syntax that selects exactly the entry's signatures, always in backticks so it can be lifted out of the entry as is; a suffix follows the closing backtick. A Match no line in retention can test ends with `(untested)`, or `(from ticket, untested)` when taken from a ticket's evidence; the survey's Matches check counts it each run (`references/sematext.md`, Checking Matches) and drops the suffix once it selects lines. Messages with one cause and one remedy (the errors of one burst, a cause and the wrapper that relays it) share an entry, whose Match ORs their fragments. A generic wrapper's fragment is always ANDed with its cause's text, so the entry doesn't hide the wrapper's other causes. Two special forms: a Match on lines outside the error filter ends with `(INFO)` or `(WARN)`, also after the backtick, and a defect found in code with no log line at all has `Match: - (no log signature)`, without backticks since it is not a query. Neither affects the residual.

When an entry's reason holds only for one burst (a rollout-order race, one client's sweep of the API), its Match is **time-boxed**: the signature's fragment AND `@timestamp:["<from>" TO "<to>"]`, in UTC, around the burst. The entry then hides only that burst, so a recurrence lands back in the residual. In Rejected, the `Revisit if:` says when a recurrence changes the verdict; the census skips it (`references/run.md`, Phase 1), and the survey that meets the recurrence finds the entry through Lookup.

A Noise entry's `7d:` field is its **baseline**: how many lines its Match selected in each Logs App (the App's error filter AND the lane's filter AND the Match; no error filter for an `(INFO)` or `(WARN)` Match) over the 7-day window of the survey that last classified it, in plain digits. Every census compares its counts with the baseline to catch entries that grew (`references/run.md`, Phase 1), and fills in a missing one, but only a survey that weighs the entry again resets it. A time-boxed Noise entry has none, since its count can only fall.

A lane's **residual** is the App's error filter from `Sources.md`, AND the lane's filter, AND NOT each Match in the lane file and in the shortlist entries whose `Lane:` is this lane. It is everything no run has classified yet, so after a lane's first run it is usually empty or small.


## Owners

Optional, and only with a tracker. Without them every ticket goes to the assignee in Integrations; with them, each ticket goes to an owner of the service its fix changes (`references/ticket.md`, Assignee).

- `Instructions.md` holds an `## Owners` table, `| Name | Tracker account |`, one row per person who owns a service.
- Each lane file's `Owners` line names the owners of its services by those names, in entries separated by `;`: ``- Owners: `<service>`, `<service>`: <name>; `<service>`: <name>, <name>``. A lane with many entries puts each on a sub-bullet under `- Owners:`.
- An entry names services as telemetry does (for a lane of scheduled jobs, the job names) and may use a glob (`` `report-*` ``). It may also narrow to code paths: `` `<service>` in `<path>/`, `<path>/`: <name> `` takes the tickets whose fix changes a file under one of those paths, and the service's plain entry takes the rest.
- Several names on one entry share its tickets in turn. A service with no entry, or with `none` as its owner, gets the assignee in Integrations.


## Shortlist

`local/shortlist.md` holds candidates that passed the duplicate check but have no ticket yet: confirmed while autonomy is "report only", not reached by a run, or blocked. One line each:

``- <signature> | Lane: <lane> | Kind: <kind> | Match: `<fragment>` | <evidence> | <YYYY-MM-DD>``

A candidate waiting on a diagnosability ticket ends with `` | Blocked by: <KEY> | Unblocks when: `<Match of the line that ticket adds>` ``. The added lines appear only there: the diagnosability ticket's own Ticketed entry matches the cluster it diagnoses, so new, unrelated failures logged through the added line still reach the residual. Once a candidate has its own ticket, it moves to its lane's Ticketed section; a candidate held back as a known issue moves to its lane's Known issues section.


## Run logs

One file per run, `local/runs/<YYYY-MM-DD-HHMM>.md`, starting with the scope and a progress checklist:

```
Scope: all lanes | lanes <x>, <y> | triage only | survey only

## Progress
- [ ] Preflight
- [ ] Census
- [ ] Survey: <lane>            one line per active lane, added after the census
- [ ] Rank
- [ ] Investigate: <candidate>  one line per candidate, added after ranking
- [ ] Ticket: <candidate>
- [ ] Report
```

Tick a box only after that unit's results are on disk (lane file, shortlist, run log). To resume a run, continue at its first open box.

Each run also has a run folder, `local/runs/<YYYY-MM-DD-HHMM>/`, for what its briefs return, saved in full as soon as each return arrives and before acting on it:

- `census-<App>.txt`: the census call's output for each Logs App, as `search_logs` returned it.
- `census.md`: the census brief's report, as returned.
- `candidates.md`: every survey's candidate entries as returned (counts, samples, `file:line`, duplicate check), one heading per candidate.
- `verdicts/<candidate>.md`: each investigation's verdict as returned, with its ticket draft. Filing adds `Filed: <KEY>` as its first line.
- `filing.md`: the filing brief's return, with each candidate's key and assignee and each comment's ticket.

Ranking, ticketing and a resumed run read from here, so a lost context or a usage limit never costs a finished brief. Leave secrets out, as everywhere; customer identifiers may stay, since the folder is personal, but tickets copy from it only what `Instructions.md` allows.

Then these sections:

- **Candidates**: `| Candidate | Lane | Kind | Outcome | Review |`, one row per candidate the run looked at (ticketed, known issue, fixed, dropped, duplicate), with one sentence of review each.
- **Watchlist**: every hit on a watchlist entry from `Instructions.md`, whatever its state.
- **Tickets**: every ticket filed, with its kind, its assignee and a one-line summary, and every PR opened. With Owners, a ticket that fell back to the assignee in Integrations says why (`references/ticket.md`, Assignee).
- **Known issues**: every candidate the run held back, with its numbers, its cost, its `Revisit if:` and the path of its verdict in the run folder, so it can be filed after the run.
- **Shortlist**: every candidate still open, ranked, with its lane and kind.
- **Needs engineer review**: what AF can't or shouldn't do itself, each item with enough detail to act on without the rest of the log: issues whose fix lies outside the repositories in `Instructions.md` (infrastructure, deployment config, another team's code), findings that need a decision AF shouldn't make (a security review, a priority), leads below the candidate bar, and actions in other people's work (a comment on their PR, replaying dead-lettered messages).
- **Shared changes**: the committed files the run changed, new Noise entries first (they hide a signature for good), and a suggested commit message.
- **Usage**: what the run cost, so runs can be compared over time. Always the work counts: each lane's residual at the census, the lanes surveyed, the candidates, the investigations, the tickets filed, and any interruptions (usage limits, restarts). Token counts only if your agent can report them: input without cache reads, and output, split into the census, surveys, investigations, filing and coordination, each with the model it ran on. When an earlier run log exists, put its figures next to this run's.
- **Proposed changes**, in three groups: **Repo layer** (edits to `_autofixer/`), **MCP feedback** (how additions or changes to the Sematext MCP Server could have made your job easier, keeping in mind MCP limitations and best practices) and **Skill feedback** (where this skill's instructions were wrong, unclear or missing something).


## Markdown tickets

Used only when `Instructions.md` names no tracker. One file per ticket, `tickets/AF-<n>.md`, numbered on from the highest existing one. Header lines, then the body described in `references/ticket.md`:

```
Status: To Do | In Progress | In Review | Done | Won't Fix
Kind: <kind>
Lane: <lane>
Created: <YYYY-MM-DD>
```

These files are committed, so the identifier rule applies to them in full.


## Identifier rule

Committed files carry no identifiers of the product's users or customers (emails, names, account, user or App ids, domains, tokens) and no credentials. They describe instead: "one customer App", "a status-page custom domain". The repo's own Sematext App ids and the team's tracker accounts (Owners) are fine. Evidence with identifiers goes in the tracker ticket, and only if `Instructions.md` allows it there. Nothing ever holds a secret. Before its report, a run checks the shared files it changed against this rule.


## Fallbacks

Used when `Instructions.md` names no tracker or code host, or when the user accepts a fallback at preflight.

- **No tracker**: Markdown tickets as above. The duplicate check also searches the code host's open PRs, since nothing else records work in progress.
- **No code host**: fix mode ends at a local branch, and the PR description goes into the ticket.
