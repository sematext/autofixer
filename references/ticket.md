# Ticket

File one ticket per confirmed candidate, best-ranked first, with no cap per run or per kind. The run report serves as the review, so file each ticket directly.

The tracker, project, issue type, title prefix (default `[AF]`), parent, sprint, assignee and estimate rules come from Integrations in `_autofixer/Instructions.md`. Without a tracker, write a Markdown ticket (below).


## Description

It must stand on its own: whoever reads it decides from it alone whether it gets fixed. It covers:

- **What** is happening: the symptom, which service, the sample log line, counts and the time range, and the query used.
- **Why and where**: the root cause with `file:line` and the mechanism.
- **Impact**: what users or the system experience, and how many accounts or Apps are affected.
- **Fix**: what will change, why that resolves it, and how it will be tested.

End with a divider (`---`) and an **Implementation notes** section for the agent that will fix the ticket in a fresh session, written from the investigation's verdict. It must let that agent start coding without an MCP query or a second investigation, so it covers:

- the files and lines to change, and every caller of that code with what it feeds it;
- the fix shape, what must not change, and the alternatives rejected and why;
- the failing test to write first: the file, the existing harness or fakes, what to assert, and how it fails today;
- the pitfalls the investigation hit (library quirks, flaky tests to avoid, shared code);
- the commands to run (tests, lint, build), and the deployed version checked against the default branch, if `Instructions.md` defines one;
- last, the evidence to re-check only if needed: the query, a sample id or timestamp.

Writing these notes costs a few hundred tokens while the context is loaded; re-deriving them later costs a second investigation.

A **Diagnosability** ticket names the exact log line or span it adds. Its blocked shortlist entry gets `| Blocked by: <KEY> | Unblocks when: <Match of that line>`. Write that Match from the exact message and attribute names the ticket specifies, preferring a field-existence test (`_exists_:<attribute>`) over a phrase, since a phrase can silently match nothing (`references/sematext.md`); check with `limit=1` that the query is accepted, even though it finds nothing yet. The ticket's own entry in the lane's Ticketed section matches the cluster it diagnoses, not the lines it adds.


## What a ticket may contain

The Policies in `Instructions.md` say whether tracker tickets may carry customer identifiers such as emails or account ids, which help confirm an issue in a customer's account. If they say nothing, tracker tickets may and Markdown tickets may not, since those are committed (`references/formats.md`, Identifier rule). No ticket ever contains a secret: API keys, App tokens, passwords, webhook URLs.


## After filing

Move the candidate from the shortlist to its lane's Ticketed section, with the new key (`references/formats.md`, Lane files), and put the key in its row of the run log's Candidates table.

Once every ticket is filed, read them back from the tracker in one query and check both directions: every field `Instructions.md` sets (parent, sprint, assignee, estimate, labels) came through, every confirmed candidate maps to exactly one ticket or comment, and every ticket maps to one candidate. A search right after filing can miss tickets the tracker hasn't indexed yet, so fetch any key it didn't return directly before treating it as missing. Fix what doesn't match before the report.


## Comments on existing tickets

Surveys and investigations propose comments; the coordinator verifies and posts them in this phase, with the same autonomy as filing tickets. Comment instead of filing when:

- **The finding is closely related to an existing ticket but not in it**: the same mechanism or a sibling of it (another service with the same faulty pattern, another caller of the same code), so that ticket's fix can widen to cover it. If the finding needs its own remedy or a different owner, file a new ticket and link the old one instead.
- **The run corrects a faulty premise** in an existing ticket (a wrong root cause, a "not observed in prod" that now is, a fix that didn't hold).
- **The run adds context the ticket lacks**, such as the cause behind an auto-created stub (a Sentry or alerting integration ticket with no analysis), current volume and dates, or evidence that it still recurs.

Every claim in a comment carries its evidence in the comment itself: the `file:line` it rests on, or the App, query, sample id and time range it came from. The coordinator re-checks each claim before posting, as it does for a Confirmed verdict, and drops any it can't back. Open with where the comment comes from (an AF run and its date), keep it to what changes the ticket's next step, and leave out what the ticket already says. No secrets, and customer identifiers only as `What a ticket may contain` allows.

Record each comment in the run log's Tickets section, and add a link from any new ticket to the tickets its description mentions.


## Without a tracker

Write `_autofixer/tickets/AF-<n>.md` (`references/formats.md`, Markdown tickets), numbered on from the highest existing ticket, with the same description. Its key is `AF-<n>`.
