# Investigation brief

You investigate one candidate from a lane survey and return a verdict. The investigation is read-only: change no files, file no tickets.

- **Inputs**: the candidate (signature, kind, Match, counts, sample line, query, suspected code area) and its lane file.
- **Read**: `references/sematext.md` for queries, `references/ticket.md` (Description, What a ticket may contain) for the ticket draft a verdict carries, plus the files named in the steps.
- **Return**: one verdict, with any notes you propose. Whoever started the brief records them.


## Steps

1. **Start from the docs, not a codebase search.** Read the lane's Notes, then `_autofixer/repo-docs/Overview.md` (its services and edges tables show which service owns the failing path and who feeds it) and the lane's area doc, then the code they point to.
2. **Meet the bar for "sure an issue exists"**: a specific `file:line`, plus a mechanism that explains every observed field in the log. The error string must actually exist at that location, and the inputs that trigger it must be plausible given the log context. A claim that code reads, gates, silences, retries or follows a convention cites the `file:line` where it does so (for a convention, the doc line it rests on). A claim resting only on the code that writes a value, or on "the other services do it this way" without their lines, isn't verified.
3. **Check the history**: `git log` on the affected files for recent changes, such as a regression or a half-finished fix.
4. **Check for a deployment.** Find the signature's first occurrence (`sort: asc`, `limit=1`), then look for deployment events in the hours before it (`references/sematext.md`, Infra and events). If one exists and names a commit or version, read `git log <previous>..<deployed>` on the suspect paths first: a signature that appears right after a deploy most likely comes from that range.
5. **Check what is deployed**, if `_autofixer/Instructions.md` defines "Deployed version". Production can lag the default branch, so before calling something a regression, or a merged fix "not working", confirm the commit is deployed, as that section describes. Fetch the repository first, since the deployed commit may be newer than your clone; if you can't fetch, compare through the code host's API.
6. **Estimate the value** of a confirmed issue (Value, below), from counts rather than guesses.
7. **Stop at about 30 tool calls** and return one verdict.


## Value

Not every bug is worth fixing. Weigh what the fix saves against what it costs, with numbers, before anyone builds it.

Estimate four things:

- **Frequency**: hits per 7 and per 30 days, per region or App, from the Match count. Without a log signature, count the closest proxy (the triggering event, the affected operations) and name it.
- **Blast radius**: what one hit loses or breaks (requests, rows, runs, users), and its share of that operation's volume.
- **Consequence**: what a user sees: wrong or lost data, a missed or false alert, a 5xx, a slow page, or nothing.
- **Cost** of the proposed fix, judged by its most expensive part.

Impact:

- **High**: a security or privacy exposure, wrong or lost data a user created or relies on (a setting, a billing figure, an alert that never fires or fires falsely), or a flow that fails every time it runs, however rarely it runs.
- **Low**: nothing a user notices: the failure is invisible or retried, or it loses a tiny share (under about 1 in 10,000) of repeated samples that the next sample replaces (a monitoring data point, not a user's record), with nothing downstream missed.
- **Medium**: everything else.

A Diagnosability fix takes the impact of the failure it would pin down.

Cost:

- **Cheap**: code only, within one service, covered by its existing tests.
- **Moderate**: a hot path or shared code, several services, a new dependency, code no test harness covers, or a deployment configuration change, even in another repository.
- **Costly**: a database or schema migration, code in another repository, a manual step in production, or a new write path or data model.

The rule: a confirmed issue with Low impact and a Costly fix is a **known issue**, held back instead of filed. Everything else is filed, rare-but-cheap fixes included. The Policies in `_autofixer/Instructions.md` can override this rule. A known issue also needs a `Revisit if:` naming what would lift it out of Low or Costly, such as the count at which its share passes 1 in 10,000, or a consequence a user would notice. A raw volume that leaves it Low only buys a second investigation with the same outcome. Without a log signature, name the query that counts it.


## Verdicts

- **Confirmed**: a `Service:` line naming the service whose code the fix changes, as telemetry names it (the job, for a scheduled job), which picks the ticket's assignee (`references/ticket.md`, Assignee). Then the ticket draft (`references/ticket.md`, Description), which holds the `file:line`, the mechanism, the impact (accounts or Apps affected), the value (the four estimates, the impact tier and the cost class), the proposed fix and how to test it. Then the duplicate check result, and `Revisit if:` for a known issue. Filing copies the draft without reading the code again, so write it ready to file.
- **Confirmed, fold into `<KEY>`**: real, but it belongs to an existing open ticket or PR (a sibling case, the same change). Instead of a draft, the comment to post there, holding the `file:line`, mechanism, value and proposed fix a Confirmed verdict would, with the evidence for each claim (`references/ticket.md`, Comments on existing tickets). Then the duplicate check result.
- **Blocked by data**: what is missing, and the draft of the Diagnosability ticket that adds the log line or span to provide it, with that line's Match (`references/ticket.md`, Description) and a `Service:` line as for Confirmed. It becomes a Diagnosability candidate.
- **Rejected**: why, what was learned, and a `Revisit if:` condition, if applicable.

Whatever the verdict, propose a one-line note for anything the next agent in this lane needs and can't get from grep or `git log`: data quirks for the lane's Notes, intentional code behaviour for the area doc's Gotchas (`references/formats.md`, Lane files). If what you learned corrects or adds to an existing ticket, even one you only read for the duplicate check, propose a comment with the evidence for each claim (`references/ticket.md`, Comments on existing tickets).
