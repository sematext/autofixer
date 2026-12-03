# Lane survey brief

You survey one lane: turn its residual into signatures, look up what the lane files already hold for them, classify the rest, check the candidates for duplicates, and record the results. The survey is triage, not investigation.

- **Inputs**: the lane file (`_autofixer/lanes/<lane>.md`), its residual count from the census with the run's window end, and any grown Noise entries, slow endpoints or failing monitors handed to it. Query the 7 days to that window end with absolute `from`/`to` times, not `now-7d`.
- **Read**: `references/sematext.md` (Logs, Traces, Infra and events), `references/formats.md` (Lane files, Shortlist), `_autofixer/Sources.md`, and the Policies in `_autofixer/Instructions.md`.
- **Write**: classifications to your own lane file only, editing entries in place (add, change, remove); never rewrite the whole file. A classification handed to you from another lane goes in only if your residual contains that signature. Return your candidates and leads; whoever started the brief records them (`references/run.md`, Phase 2).


## Steps

1. **Peel** the residual into signatures with an aggregation (`references/sematext.md`, Logs: Peeling signatures), unless the census counted 0. It also gives each signature's count, days, first and last occurrence, causes and a sample line, which steps 3 and 6 use instead of a query each. Peel each grown Noise entry's lines the same way, in a call of their own: the lane's filter AND its Match, under the error filter unless the Match is `(INFO)` or `(WARN)`.
2. **Look up** what the lane files already hold for your signatures, before classifying anything (Lookup, below). A grown Noise entry skips this step: its own entry and other lanes' copies of it are what is being weighed again, so they settle nothing.
3. **Classify every signature step 2 didn't settle** against "What counts as actionable" below, and each grown Noise entry again like a new signature: its reason is a claim to check against the new numbers and the code, not a verdict, and the Closed tickets rules (Duplicate check, below) apply to the tickets it names. Growth from the same statement and cause that the code still handles correctly (more traffic, more clients) keeps it Noise; a new statement or cause behind the growth is classified on its own, with the Match narrowed so it stops hiding it. **L1** signatures (seen on 2+ separate days in the 7 and still happening in the 48h before the window end, by the peel's days and last occurrence) rank above **L2** (the rest, including signatures seen on a single day), but both are always classified: rare flows such as team invites or plan changes only ever show up in L2. Judge slow endpoints as the Latency kind. For a failing monitor, read the service's errors and traces inside the `Correlate:` window of its failures; a failure from a single location usually points to the network, not the code.
4. **Check every candidate for duplicates**, and refresh the lane's Ticketed entries (Duplicate check, below).
5. **Record** every signature you classified under Noise, Rejected or Ticketed in the lane file, once one call has checked all your new and changed Matches (`references/sematext.md`, Checking Matches), or under Known issues when another lane already holds it as one (ending `| See: <lane>`). Every Noise entry you add, or whose Match you change, carries its baseline for each Logs App you read (`references/formats.md`, Lane files), from that check's top-level count; an `(INFO)` or `(WARN)` Match is counted on its own, without the error filter, and a time-boxed one has no baseline. A grown entry that stays Noise with its Match unchanged takes the census counts instead. Every other baseline, and those for Apps you didn't read, stays as it is. A grown entry that leaves Noise is moved or removed, so its Match stops hiding its lines. Candidates without a ticket go in the list you return.
6. **Return up to 10 candidates**, each with: signature, kind, Match, counts and days, a sample line, the query used, the affected Apps and whatever else the Policies ask for, the suspected code area, why it looks fixable, and how confident you are. A candidate needs no proven mechanism: its investigation looks for one. But any claim you make about what code does (reads, gates, retries, what sibling services do) cites the `file:line` where it does so. Then return your **leads**, one line each with the query or `file:line` it rests on: findings below the candidate bar, such as a suspicion the data can't confirm or a remedy outside the code (a rollout order, infra). A lead's signature still gets its Noise or Rejected entry, so later runs don't return it again.


## Lookup

Lane filters don't overlap, so a line logged by shared code reaches every lane whose services log it, and an entry hides it only from its own lane's residual. Search all lane files, your own included, and the shortlist once for all your signatures: case-insensitive, one fixed-text pattern per signature (e.g. `grep -i -F -e '<text>' -e '<text>' _autofixer/lanes/*.md _autofixer/local/shortlist.md`). Take each message's fixed text up to its first variable part (an id, a path, a name), the text a Match would quote; a generic cause such as `connection refused` hits unrelated entries. A generic wrapper (a catch-all handler's `Unhandled exception in request`) means nothing without its cause, so search for the cause's text instead, and write its Match as the wrapper's fragment AND the cause's text. Notes lines are context, not entries. For each signature with hits:

- **Same meaning** (same code path, same outcome): check the hit's Match before copying it. Count it: it must select this signature's lines in your residual, which a Match time-boxed to another lane's burst doesn't. Where the code logs the same text from more than one place (one code search for all hits), the Match must tell them apart. Then copy the entry into the same section with its Match and your own counts and date. A Ticketed or Known issues copy ends with `| See: <lane holding the original>`; any other copy keeps the hit's `See:` unless it names your own lane. Don't classify it again.
- **Its Match is too broad** (it also hides another place that logs the same text, at another level or with another outcome), as when hits differ only in their Match: copy the narrowest one that still selects all your lines, and say in its reason what the broader Match also hides. Don't edit the other lane's file: the coordinator aligns the copies (`references/run.md`, Phase 3).
- **Another meaning here** (another outcome, tolerance or Policy in this service), or hits whose reasons disagree: classify it yourself in step 3, naming the closest entry and how yours differs. Hits whose reasons agree but whose sections differ include a stale copy: follow the Ticketed one.
- **Not current**: a Ticketed hit also goes through the ticket rules of the Duplicate check (a Done ticket whose line still recurs is fair game), and a Rejected or Known issues hit whose `Revisit if:` your counts already meet doesn't apply.
- **A hit in your own file** with the same meaning means that entry's Match misses these lines: fix it there. An own Match that also hides another signature's lines (`references/sematext.md`, Checking Matches) is too broad: narrow it in place, say in its reason what it no longer hides, and classify the lines it releases in this survey. A hit on one of your own time-boxed entries is a recurrence, not a miss: leave its Match as it is and weigh its `Revisit if:` (Not current).
- **A hit on the shortlist** with the same meaning is a candidate a run already found: return yours naming that entry, so ranking keeps one (`references/run.md`, Phase 3). If its `Lane:` is yours, its Match misses these lines: say so.
- **A hit in a lane that reads another Logs App** (its `Logs:` line) lends its reason, not its Match: write and count your own.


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
- **A burst from this repository's own rollout order** (a schema migration or config change landing before or after the code that depends on it): Rejected with a time-boxed Match (`references/formats.md`, Lane files) and `Revisit if: a later rollout repeats it`, plus a lead naming the rollout fix (such as expand-then-contract migrations). Not Noise, since the cause is this repository's, and not a candidate, since the code on each side is correct once the rollout completes. A repeat gets its own time-boxed entry, and its lead names the earlier bursts.
- **A defect whose evidence is outside the error filter** (an INFO or WARN line that shows wrong behaviour, usually reached through a lead from another lane or an investigation): a candidate with a Match on those lines marked `(INFO)` or `(WARN)`. Unlike other candidates, it needs a suspected mechanism with its `file:line`, since an INFO or WARN line alone shows no defect.
- **A defect with no log signature at all**, found by reading code (for example while investigating another candidate): a candidate only when the code alone confirms it and it has security or data-loss impact; its entry carries `Match: - (no log signature)`. Anything weaker is a lead (step 6).
- **No usable log Match**, such as a Synthetics monitor failure traced to infra, or an expected condition flooding WARN outside the error filter: a dated lane Note with the monitor or line and its cause, not a Noise or Rejected entry.


## Duplicate check

Before any digging, in this order:

1. **Shared Ticketed and Known issues entries** in every lane file, since a teammate may have ticketed or held back the same failure from another lane. Step 2 already searched them by message text; search here by the affected class or function. A Rejected or Noise entry whose lines your candidate's mechanism explains (a "one-off" that is the same race) is related: return it with the candidate and leave it as it is (`references/ticket.md`, After filing).
2. **The tracker**: a text search on the signature and on the affected class or function, with the tool `Instructions.md` names. If an open ticket covers it, record it under Ticketed with that key, also when the ticket is broader than the signature but finishing it makes the signature stop (a cutover, a removal), or when it is an auto-created stub with no analysis. If what you found adds to that ticket (a sibling case, a corrected premise, the cause a stub lacks), return a proposed comment with its evidence (`references/ticket.md`, Comments on existing tickets).
3. **Open PRs on the code host**, only when no tracker is configured. Then they are the only record of work in progress.

**Closed tickets** (Won't Fix, Done) need judgement rather than an automatic skip. Read them, including the comments, and work out *why* they were closed:

- A closed ticket blocks only the remedy it rejected. If the same remedy was closed for a reason that still holds (deemed unimportant, accepted behaviour), it's Noise. If it was closed for its value with a revisit condition, record it under Ticketed as `Won't Fix: <why>; revisit if <condition>` instead, so the census keeps checking it.
- Anything else is fair game: a different root cause, a different remedy that sidesteps the reason it was closed (e.g. "we can't stop clients disconnecting" vs "we shouldn't log disconnects as ERROR"), or a fix that shipped but didn't work (the error still recurs after the fix was deployed).
- The new ticket must state in its own words how it differs from the earlier one, and link it if the tracker supports links.

**Ticketed entries already in the lane**: refresh their status with one tracker query for the lane's keys, copies ending in `See:` included. An entry already marked `Done:` by its fix stays so while its ticket is in review; only a reopened ticket changes it. A ticket someone closed as Won't Fix gets `Won't Fix: <why>` from its closing comment (`references/formats.md`, Lane files). When a ticket is Done, count its Match since the fix was deployed (the deployment that shipped it, `references/sematext.md`, Infra and events; without one, the ticket's resolution date): still recurring makes it fair game as above; gone means the fix holds, so say so in the entry with that date (`fix holds: 0 since <date>`), which later runs reuse. Count all of them in one `filters` aggregation. If the fix changed the line (a new level or text), point the Match at the post-fix line, or the entry silently matches nothing.


## Budget

About 40 tool calls for the lane, plus one or two per candidate for the duplicate check, once most of its signatures are classified. A lane's first survey sees every signature as new and can take 60-120; later runs only see what is new.
