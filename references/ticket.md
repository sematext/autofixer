# Ticket

File one ticket per confirmed candidate, best-ranked first, with no cap per run or per kind. Known issues aren't filed (`references/investigate.md`, Value). The run report serves as the review, so file each ticket directly.

Each ticket is filed from its draft: the verdict its investigation returned (`references/investigate.md`, Verdicts), saved in the run folder and re-checked before filing (`references/run.md`, Phase 4). File the draft as written, adding only the fields below: rewording it costs tokens and can lose what the investigation pinned down. Once a ticket is filed, add `Filed: <KEY>` as the first line of its verdict file, so filing that has to start over skips it.

The tracker, project, issue type, title prefix (default `[AF]`), parent, sprint, assignee and estimate rules come from Integrations in `_autofixer/Instructions.md`, unless its Owners pick the assignee (Assignee, below). Without a tracker, write a Markdown ticket (below).


## Description

The investigation writes it while its context is loaded, under a one-line title without the prefix. It must stand on its own: whoever reads it decides from it alone whether it gets fixed. It covers:

- **What** is happening: the symptom, which service, the sample log line, counts and the time range, and the query used.
- **Why and where**: the root cause with `file:line` and the mechanism.
- **Impact and value**: what users or the system experience, how many accounts or Apps are affected, and the value in one line: frequency, blast radius per hit, impact tier and the fix's cost class (`references/investigate.md`, Value). Fix mode re-checks the fix against this line.
- **Fix**: what will change, why that resolves it, and how it will be tested.

End with a divider (`---`) and an **Implementation notes** section for the agent that will fix the ticket in a fresh session. It must let that agent start coding without an MCP query or a second investigation, so it covers:

- the files and lines to change, and every caller of that code with what it feeds it;
- the fix shape, what must not change, and the alternatives rejected and why;
- the failing test to write first: the file, the existing harness or fakes, what to assert, and how it fails today;
- the pitfalls the investigation hit (library quirks, flaky tests to avoid, shared code);
- the commands to run (tests, lint, build), and the deployed version checked against the default branch, if `Instructions.md` defines one;
- last, the evidence to re-check only if needed: the query, a sample id or timestamp.

Writing these notes costs a few hundred tokens while the context is loaded; re-deriving them later costs a second investigation.

A **Diagnosability** ticket names the exact log line or span it adds. Its draft also gives the Match of that line, written from the exact message and attribute names the ticket specifies, preferring a field-existence test (`_exists_:<attribute>`) over a phrase, since a phrase can silently match nothing (`references/sematext.md`). Once the ticket is filed, its blocked shortlist entry gets `` | Blocked by: <KEY> | Unblocks when: `<that Match>` ``; check with `limit=1` that the query is accepted, even though it finds nothing yet. The ticket's own entry in the lane's Ticketed section matches the cluster it diagnoses, not the lines it adds.


## What a ticket may contain

The Policies in `Instructions.md` say whether tracker tickets may carry customer identifiers such as emails or account ids, which help confirm an issue in a customer's account. If they say nothing, tracker tickets may and Markdown tickets may not, since those are committed (`references/formats.md`, Identifier rule). No ticket ever contains a secret: API keys, App tokens, passwords, webhook URLs.


## Assignee

Without an `## Owners` section in `Instructions.md`, every ticket goes to the assignee in Integrations. With one, each ticket goes to an owner of the service on its verdict's `Service:` line (`references/formats.md`, Owners):

1. Find that service's entries in the `Owners` lines of all lane files, since the fix may change another lane's service. An entry with paths wins over the plain one when the Implementation notes change a file under one of its paths.
2. One name: that person. Several: the one at position N modulo their count, counting from 0 in the order listed, where N is the number of entries in the Ticketed section of the lane file holding the entry. Each ticket filed adds an entry there, so the next ticket goes to the next owner, across runs too.
3. No entry, `none`, or a name missing from the Owners table: the assignee in Integrations, noting why with the ticket's key.

Assign the ticket to that name's tracker account.


## After filing

Move the candidate from the shortlist to its lane's Ticketed section, with the new key (`references/formats.md`, Lane files), and put the key in its row of the run log's Candidates table, or return it when a filing brief files it (`references/run.md`, Phase 5). An entry its survey returned as related (`references/survey.md`, Duplicate check) moves to its own lane's Ticketed section with the same key and the candidate's kind, keeping its Match, and ends `| See: <candidate's lane>` when that is another lane.

Once every ticket is filed, read them back from the tracker in one query and check both directions: every field `Instructions.md` sets (parent, sprint, estimate, labels) and each ticket's assignee came through, every confirmed candidate maps to exactly one ticket, comment or Known issues entry, and every ticket maps to one candidate. A search right after filing can miss tickets the tracker hasn't indexed yet, so fetch any key it didn't return directly before treating it as missing. Fix what doesn't match before the report.


## Comments on existing tickets

Surveys and investigations propose comments; the coordinator verifies them and the filing posts them, with the same autonomy as filing tickets. Comment instead of filing when:

- **The finding is closely related to an existing ticket but not in it**: the same mechanism or a sibling of it (another service with the same faulty pattern, another caller of the same code), so that ticket's fix can widen to cover it. If the finding needs its own remedy or a different owner, file a new ticket and link the old one instead.
- **The run corrects a faulty premise** in an existing ticket (a wrong root cause, a "not observed in prod" that now is, a fix that didn't hold).
- **The run adds context the ticket lacks**, such as the cause behind an auto-created stub (a Sentry or alerting integration ticket with no analysis), current volume and dates, or evidence that it still recurs.

Every claim in a comment carries its evidence in the comment itself: the `file:line` it rests on, or the App, query, sample id and time range it came from. The coordinator re-checks each claim before posting, as it does for a Confirmed verdict, and drops any it can't back. Open with where the comment comes from (an AF run and its date), keep it to what changes the ticket's next step, and leave out what the ticket already says. No secrets, and customer identifiers only as `What a ticket may contain` allows. Skip a comment the ticket already carries, so filing that starts over doesn't post it twice.

Record each comment in the run log's Tickets section (a filing brief returns them instead), and add a link from any new ticket to the tickets its description mentions.


## Filing a known issue

A run holds back a known issue instead of filing it (`references/investigate.md`, Value). When the user asks to file one after the run, preflight runs first, then:

1. Find its entry in the lane's Known issues section, or in the run log's Known issues section if a later census deleted it, and its verdict in the run folder (`_autofixer/local/runs/<run>/verdicts/`). If the user's words fit more than one entry, ask which. If the verdict isn't on this machine, say because a teammate's run held it back, investigate the entry first (`references/investigate.md`).
2. Re-check the verdict's `file:line` against the current default branch, and its counts with one query each, and correct its draft where they changed. Without the Sematext MCP, keep the verdict's counts and say so in the ticket.
3. File it as above. The Impact and value line says it was held back as a known issue and filed on request, so fix mode doesn't hold it back again.
4. Move the entry from Known issues to Ticketed with the new key, and put the key in its row of the run log's Candidates table, if that log is on this machine.


## Without a tracker

Write `_autofixer/tickets/AF-<n>.md` (`references/formats.md`, Markdown tickets), numbered on from the highest existing ticket, with the same description. Its key is `AF-<n>`.
