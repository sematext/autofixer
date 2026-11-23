# Lane survey brief

You survey one lane: turn its residual into signatures, classify every one, check the candidates for duplicates, and record the results. The survey is triage, not investigation.

- **Inputs**: the lane file (`_autofixer/lanes/<lane>.md`), its residual count from the census with the run's window end, and any slow endpoints or failing monitors handed to it. Query the 7 days to that window end with absolute `from`/`to` times, not `now-7d`.
- **Read**: `references/sematext.md` (Logs, Traces), `references/formats.md` (Lane files, Shortlist), `_autofixer/Sources.md`, and the Policies in `_autofixer/Instructions.md`.
- **Write**: classifications to your own lane file only, editing entries in place (add, change, remove); never rewrite the whole file. A classification handed to you from another lane goes in only if your residual contains that signature. Return your candidates; whoever started the brief records them in the run log and on the shortlist.


## Steps

1. **Peel** the residual into signatures (`references/sematext.md`, Logs).
2. **Classify the whole residual** against "What counts as actionable" below. **L1** signatures (seen on 2+ separate days in the last 7 and still happening within the last 48h) rank above **L2** (the rest, including signatures seen on a single day), but both are always classified: rare flows such as team invites or plan changes only ever show up in L2. Judge slow endpoints as the Latency kind. For a failing monitor, read the service's errors and traces inside the `Correlate:` window of its failures; a failure from a single location usually points to the network, not the code.
3. **Check every candidate for duplicates** (below).
4. **Record** every signature you classified under Noise, Rejected or Ticketed in the lane file, or under Known issues when another lane already holds it as one (ending `| See: <lane>`). Candidates without a ticket go in the list you return.
5. **Return up to 10 candidates**, each with: signature, kind, Match, counts and days, a sample line, the query used, the affected Apps and whatever else the Policies ask for, the suspected code area, why it looks fixable, and how confident you are. Any claim about what code does (reads, gates, retries, how sibling services handle it) cites its `file:line`, by the same bar as `references/investigate.md`.


## What counts as actionable

A signature is a candidate when this repository's code is at fault in one of these ways. Its kind goes on the entry.

- **Bug**: uncaught exceptions, 5xx responses, wrong results from the code's own logic. A 4xx counts only when the code is at fault: its own frontend sends a malformed request, or its validation rejects input that is actually valid.
- **Resilience**: an infra event (restart, node drain, a dependency down or slow) that the code handles badly: it drops data, records a wrong final result, never retries, or logs a misleading outcome. The test: would the outcome be correct once the dependency is back? If the code already retries, backs off or recovers, and the ERROR is just the trace of that, it's Noise.
- **Diagnosability**: a real failure, recurring on 2+ days, whose root cause can't be pinned because the failing input (the query, the payload shape, the computed value) is never logged and there is no cheap local reproduction. The ticket adds the log line or span that would pin it, and the blocked signature goes on the shortlist with `Blocked by` and `Unblocks when`. Without this kind, runs lose dozens of calls chasing such clusters.
- **Log hygiene**: an expected condition (a client disconnect, a downstream outage the code already survives) logged at ERROR, often with a stack trace, at 1,000+/7d or as the lane's top signature. The remedy changes the level, drops the stack trace or aggregates; it never removes the signal. A log line that carries a credential or session secret (a cookie, an API key, a password) is Log hygiene at any volume and any level: the remedy drops the value or logs a short non-reversible fingerprint.
- **Latency**: a slow endpoint, judged by latency and request count instead of errors.

These are Noise, with the reason:

- The cause and the fix live outside the repositories in `Instructions.md` (other repositories, third-party software, infra), and the code behaves correctly.
- Customer input or client behaviour that the code correctly rejects or survives.
- A one-off burst that the code handled correctly.

Then apply the Policies in `_autofixer/Instructions.md`. They can add rules or override these.

Cases the rules above don't settle on their own:

- **Out of scope by a Policy** (a service mid-migration, a component another team owns): Rejected, with the Policy as the reason and a `Revisit if:` that names the event bringing it into scope (a cutover, a migration closing). Not Noise, which would hide it for good.
- **An expected condition at ERROR below the Log hygiene bar**: Rejected, with `Revisit if: more than 1,000/7d or it becomes the lane's top signature`. It's a small defect, not someone else's problem, so not Noise.
- **A defect whose evidence is outside the error filter** (an INFO or WARN line that shows wrong behaviour, usually reached through a lead from another lane or an investigation): a candidate like any other, with a Match on those lines marked `(INFO)` or `(WARN)`. It still needs a mechanism in the code.
- **A defect with no log signature at all**, found by reading code (for example while investigating another candidate): a candidate only when the code alone confirms it and it has security or data-loss impact; its entry carries `Match: - (no log signature)`. Anything weaker goes into the report as a lead.
- **No usable log Match**, such as a Synthetics monitor failure traced to infra, or an expected condition flooding WARN outside the error filter: a dated lane Note with the monitor or line and its cause, not a Noise or Rejected entry.


## Duplicate check

Before any digging, in this order:

1. **Shared Ticketed and Known issues entries** in every lane file, since a teammate may have ticketed or held back the same failure from another lane.
2. **The tracker**: a text search on the signature and on the affected class or function, with the tool `Instructions.md` names. If an open ticket covers it, record it under Ticketed with that key, also when the ticket is broader than the signature but finishing it makes the signature stop (a cutover, a removal), or when it is an auto-created stub with no analysis. If what you found adds to that ticket (a sibling case, a corrected premise, the cause a stub lacks), return a proposed comment with its evidence (`references/ticket.md`, Comments on existing tickets).
3. **Open PRs on the code host**, only when no tracker is configured. Then they are the only record of work in progress.

**Closed tickets** (Won't Fix, Done) need judgement rather than an automatic skip. Read them, including the comments, and work out *why* they were closed:

- A closed ticket blocks only the remedy it rejected. If the same remedy was closed for a reason that still holds (deemed unimportant, accepted behaviour), it's Noise. If it was closed for its value with a revisit condition, record it under Ticketed as `Won't Fix: <why>; revisit if <condition>` instead, so the census keeps checking it.
- Anything else is fair game: a different root cause, a different remedy that sidesteps the reason it was closed (e.g. "we can't stop clients disconnecting" vs "we shouldn't log disconnects as ERROR"), or a fix that shipped but didn't work (the error still recurs after the fix was deployed).
- The new ticket must state in its own words how it differs from the earlier one, and link it if the tracker supports links.

**Ticketed entries already in the lane**: refresh their status with one tracker query for the lane's keys. An entry already marked `Done:` by its fix stays so while its ticket is in review; only a reopened ticket changes it. A ticket someone closed as Won't Fix gets `Won't Fix: <why>` from its closing comment (`references/formats.md`, Lane files). When a ticket is Done, count its Match since the fix was deployed: still recurring makes it fair game as above; gone means the fix holds, so say so in the entry. If the fix changed the line (a new level or text), point the Match at the post-fix line, or the entry silently matches nothing.


## Budget

About 40 tool calls for the lane, plus one or two per candidate for the duplicate check, once most of its signatures are classified. A lane's first survey sees every signature as new and can take 60-120; later runs only see what is new.
