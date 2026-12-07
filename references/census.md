# Census brief

You count what each lane in scope faces this run, so the coordinator knows which lanes to survey and what to hand each one. The census follows fixed steps: it counts and records, and leaves weighing what it finds to the surveys.

- **Inputs**: the run's scope, its window end (an absolute UTC time) and its run folder. Every count uses `from`/`to` as absolute times against that end, never relative ones like `now-7d`.
- **Read**: `_autofixer/Sources.md`, the Watchlist in `_autofixer/Instructions.md`, and `references/formats.md` (Lane files).
- **Write**: the lane files (baselines, deleted entries, a rewritten Logs line) and the run folder. No other brief runs during the census. The run log is the coordinator's, so return what belongs in it (Report, below).


## Steps

- For each Logs App the lane files read, one `search_logs` call counts every lane's residual over the 7 days to the window end, every lane's filter over the last 24h, and every Noise entry's Match. From the repository root, build its body with the skill's `scripts/census.py body --app <App> --error-filter '<the App's error filter from Sources.md>' --end <window end>`, call `search_logs` on the App with the `from` and `to` it prints, save the output to the run folder as `census-<App>.txt`, then run `scripts/census.py read --app <App> --output <that file> --write`. If the call fails with `too_many_nested_clauses`, build the body again with a lower `--bare`, unless the script warned about a single Match: lowering can't split one Match, so scope that Match's bare terms to fields (`references/sematext.md`, Logs) in its entry. If the script stops on a lane's Logs line, rewrite that line in the form `references/formats.md` gives (Lane files). If the call fails otherwise, per-lane `query_logs` counts (`limit=1`) still work, and so do they for any key the report lists as missing; a lane whose residual is missing counts as active.
- Lanes with an empty residual are skipped, unless something below makes them active. A lane whose filter matched no line at all in the last 24h, even without the error filter, has a broken filter (a renamed service or label): report it rather than skipping the lane.
- A Noise entry has **grown** when its count is at least 10 times its baseline (`references/formats.md`, Lane files) and at least 100: an expected condition that grows that much may have turned into a real failure. Keep the entry and hand it to its lane's survey, which weighs it again; the lane is active even with an empty residual. The census never updates a baseline, so slow growth still adds up; an entry without one for this App gets this census's count (`--write`), with no comparison.
- Run `get_traces_overview` over 24h once on each Traces App in `Sources.md`, and hand each Top Slow Endpoint to the lane that owns its service. A lane with slow endpoints is active even with an empty residual.
- Run `list_synthetics_failed_runs` over 7 days once on each Synthetics App in `Sources.md` marked Detect, and hand each failing monitor, with its failure windows, to the lane that owns the endpoint it checks (`_autofixer/repo-docs/Overview.md` maps URL prefixes and hosts to services). A lane with failing monitors is active even with an empty residual.
- Check every Watchlist entry in `Instructions.md`, whatever its state.
- For each Rejected or Known issues entry whose `Revisit if:` is about recurrence or volume, check it with one count, except a time-boxed one (a recurrence reaches the residual by itself). If the condition is met, delete the entry, so its signature is back in the residual and gets weighed again with fresh numbers.
- For each Ticketed entry whose status is `Won't Fix` with a `revisit if`, the same count. If it is met, the ticket may deserve reopening: report it.


## Report

Return, in this order:

- each App's `census.py read` report, as printed;
- the active lanes, each with its residual count over the 7 days to the window end and what it is handed: grown Noise entries (signature, baseline and census count per App), slow endpoints, failing monitors with their failure windows, or none;
- broken lane filters;
- every Watchlist hit, whatever its state;
- the Rejected and Known issues entries deleted because their `Revisit if:` was met, with their counts, and the `Won't Fix` tickets whose `revisit if` is met;
- any call that failed, and what replaced it.
