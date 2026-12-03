# Run mode

A run finds candidates in the observability data, investigates them, and files a ticket for each confirmed one. Once preflight (`SKILL.md`) passes, it follows the phases below in order without stopping for input. It covers every lane in scope and ends with the report: by then every confirmed candidate has a ticket with its What, Why and Where, plus Implementation notes for whoever fixes it, or is a known issue whose fix would cost far more than it saves. There is no cap on candidates, investigations or tickets. Fixes happen later, one ticket per session (`references/fix.md`), so each fix starts from fresh context and its notes spare it a second investigation.

Read before starting: `_autofixer/Instructions.md`, `_autofixer/Sources.md`, `references/formats.md`. Each phase names what else to read.


## Start

Create the run log (`references/formats.md`, Run logs) with the scope the user asked for and the progress checklist, then tick Preflight. If the user asked to continue a run, open the newest run log instead and resume at its first open box, reading what earlier briefs returned from its run folder.


## Lanes

The survey is split into lanes, one per significant service or tightly coupled group, so a noisy service can't bury a quiet one. Each lane file holds the lane's scope and every signature it has already classified (`references/formats.md`, Lane files), so its residual holds only what no run has classified yet. Every lane in scope runs.


## Phase 1: Census

Fix the run's window first: record its end as an absolute timestamp in the run log (the start of the census, in UTC). Every count in the run, the briefs' included, uses `from`/`to` as absolute times against that end instead of relative ones like `now-7d`, so counts stay comparable however late a brief runs or resumes.

- For each Logs App the lane files read, one `search_logs` call counts every lane's residual over the 7 days to the window end, every lane's filter over the last 24h, and every Noise entry's Match. From the repository root, build its body with the skill's `scripts/census.py body --app <App> --error-filter '<the App's error filter from Sources.md>' --end <window end>`, call `search_logs` on the App with the `from` and `to` it prints, save the output to the run folder as `census-<App>.txt`, then run `scripts/census.py read --app <App> --output <that file> --write` and copy its report into the run log. If the call fails with `too_many_nested_clauses`, build the body again with a lower `--bare`, unless the script warned about a single Match: lowering can't split one Match, so scope that Match's bare terms to fields (`references/sematext.md`, Logs) in its entry. If the script stops on a lane's Logs line, rewrite that line in the form `references/formats.md` gives (Lane files). If the call fails otherwise, per-lane `query_logs` counts (`limit=1`) still work, and so do they for any key the report lists as missing; a lane whose residual is missing counts as active.
- Lanes with an empty residual are skipped, unless something below makes them active. A lane whose filter matched no line at all in the last 24h, even without the error filter, has a broken filter (a renamed service or label): report it rather than skipping the lane.
- A Noise entry has **grown** when its count is at least 10 times its baseline (`references/formats.md`, Lane files) and at least 100: an expected condition that grows that much may have turned into a real failure. Keep the entry and hand it to its lane's survey, which weighs it again; the lane is active even with an empty residual. The census never updates a baseline, so slow growth still adds up; an entry without one for this App gets this census's count (`--write`), with no comparison.
- Run `get_traces_overview` over 24h once on each Traces App in `Sources.md`, and hand each Top Slow Endpoint to the lane that owns its service. A lane with slow endpoints is active even with an empty residual.
- Run `list_synthetics_failed_runs` over 7 days once on each Synthetics App in `Sources.md` marked Detect, and hand each failing monitor, with its failure windows, to the lane that owns the endpoint it checks (`_autofixer/repo-docs/Overview.md` maps URL prefixes and hosts to services). A lane with failing monitors is active even with an empty residual.
- Check every Watchlist entry in `Instructions.md`, whatever its state, and record the hits in the run log.
- For each Rejected or Known issues entry whose `Revisit if:` is about recurrence or volume, check it with one count, except a time-boxed one (a recurrence reaches the residual by itself). If the condition is met, delete the entry, so its signature is back in the residual and gets weighed again with fresh numbers.
- For each Ticketed entry whose status is `Won't Fix` with a `revisit if`, the same count. If it is met, list the ticket under Needs engineer review, since it may deserve reopening.
- Add one Survey line per active lane to the checklist.


## Phase 2: Survey

One brief per active lane: "Read `references/survey.md`, then survey `_autofixer/lanes/<lane>.md`. Residual: <count> over the 7 days to <window end, UTC>. Grown Noise: <each entry's signature, with its baseline and census count per App, or none>. Slow endpoints: <list or none>. Failing monitors: <list or none>." The brief writes its classifications to its own lane file and returns its candidates and leads. Save the return in full to the run folder (`references/formats.md`, Run logs) as soon as it arrives, then record the candidates in the run log and on the shortlist (a candidate that names a shortlist entry updates that entry), and the leads under Needs engineer review, and tick the lane's box. One writer per file keeps parallel briefs from overwriting each other: a brief writes only its own lane file, and the run log, the shortlist and the repo docs are yours. When you hand one brief a classification another lane settled (a shared signature, a ticket that covers it), tell it to record the entry only if its own residual contains that signature.

If you can delegate, run up to `parallel_briefs` briefs at once (`references/formats.md`, Per-user settings; 2 if unset). Every brief in flight adds to how fast the run uses up the agent's usage limit, and a brief stopped by the limit has to be resumed or redone, often after its cached context has expired. If a brief stops on a usage limit, halve the number in flight (at least 1) for the rest of the run. If a delegated brief dies on a usage limit or an error, resume it if your agent can (that keeps its context); otherwise start it again from the brief, since its finished work is already on disk.


## Phase 3: Rank

Merge the candidates the lanes returned with the shortlist entries left by earlier runs.

- **Cross-lane duplicates**: when two lanes report the same failure (a database error and the error line of the service that built the query, a downstream error relayed by its caller), keep one candidate, under the lane that owns the code. The edges table in `_autofixer/repo-docs/Overview.md` shows who calls whom. The other lane keeps its entry, which holds the Match for its own residual, and ends it with `| See: <owning lane>`.
- **Match consistency**: surveys copy each other's entries for lines logged by shared code (`references/survey.md`, Lookup), and the copies must not drift apart. Take the Matches of the entries this run added, or whose Match it changed, in the lane files (`git diff`), and search all lane files once for the text they quote. Among lanes that read the same Logs App, where entries for one line hold different Matches, either they split it on purpose (by service, caller, path or level) or the broader one also hides lines that matter: narrow every copy to the right Match and carry over the narrower entry's reason for it. If you can't tell which, list it under Needs engineer review. The briefs have finished, so no one else is writing those files.
- **Carried-over entries**: check each shortlist entry with one count. If it hasn't been seen in the last 7 days, move it to its lane's Rejected section ("stopped"). An entry with `Blocked by` counts its `Unblocks when` Match instead, and is skipped until that line shows up. If the blocking ticket is Done and deployed but that Match still finds nothing while the original signature keeps recurring, the Match is wrong: rewrite it from the shipped code, and count again.

Then rank, applying the Policies in `Instructions.md`:

1. User impact: a 5xx users see, or lost or wrong data, first; then latency; then a background error; then a log-only error.
2. Confidence that it is fixable in this repository.
3. Spread: distinct days, instances and accounts affected.
4. Raw volume.

Every candidate goes to Phase 4, in that order. Add one Investigate line per candidate to the checklist.


## Phase 4: Investigate

One brief per candidate, in rank order: "Read `references/investigate.md`, then investigate this candidate from `_autofixer/lanes/<lane>.md`: <the survey's candidate entry>." Delegate as in Phase 2, and save each verdict in full to the run folder as soon as it arrives.

Before a Confirmed verdict becomes a ticket, re-verify it against the code yourself: the line exists, and the mechanism explains every logged field. Then check its value (`references/investigate.md`, Value): count anything the verdict estimated instead of counting, and apply the rule. A known issue moves from the shortlist to its lane's Known issues section (`references/formats.md`, Lane files) instead of Phase 5, with a `Revisit if:` of your own if the verdict lacks one. Its verdict stays in the run folder, so it can be filed after the run without a second investigation. Record each verdict in the run log, Rejected ones also in the lane file, and any notes a verdict proposes in the lane's Notes or the area doc's Gotchas. A Blocked by data verdict becomes a Diagnosability candidate. A "Confirmed, fold into `<KEY>`" verdict becomes a comment in Phase 5, not a ticket.

When a verdict splits its candidate in two, or reveals a new one along the way, add the new candidate to the checklist and to `candidates.md` in the run folder. If the verdict already meets the bar for it, re-verify it, check its value and ticket it like the others; otherwise give it its own investigation.


## Phase 5: Ticket

File the confirmed candidates per `references/ticket.md`, best-ranked first, then post the comments the briefs proposed on existing tickets, after checking each claim's evidence (`references/ticket.md`, Comments on existing tickets). If Autonomy in `Instructions.md` is "report only", or the run is "triage only", skip this phase, put the confirmed candidates on the shortlist and list the proposed comments in the report.


## Report

Before writing it, check every committed file the run changed against the identifier rule (`references/formats.md`) and fix every hit.

Then report, in the run log and to the user:

- Watchlist hits, whatever their state. They need a human's eyes even when AF can't fix them.
- Every ticket filed, with its kind and one line.
- Known issues, flagged: each candidate held back because its fix would cost far more than it saves, with its numbers, its cost and its `Revisit if:`. The run doesn't stop to ask about them; after it, the user can say "file the known issue <signature>" (`references/ticket.md`, Filing a known issue).
- The shortlist.
- The shared files changed, new Noise entries first, with a suggested commit message. Don't commit them unless `Instructions.md` allows it.
- Usage: the run's work counts and, if your agent can report them, its token counts (`references/formats.md`, Run logs).
- Needs engineer review: what AF can't or shouldn't do itself, each item with enough detail to act on without the run log (`references/formats.md`, Run logs).
- Proposed changes, in three groups: Repo layer, MCP Server feedback and Skill feedback.

Tick Report. The run ends here.


## Scoped runs

- "Only lanes X and Y": every phase, for those lanes only; Match consistency (Phase 3) still fixes their copies in other lanes.
- "Survey only": stop after Phase 2, run Match consistency (Phase 3), and report the candidates.
- "Triage only": stop before Phase 5 and report the confirmed candidates.


## Budgets

A lane survey takes about 40 tool calls, plus one or two per candidate for the duplicate check, once most of the lane's signatures are classified. A lane's first survey sees every signature as new and can take 60-120. An investigation takes about 40, then returns a verdict. Later runs only see what is new, so they cost far less than the first.
