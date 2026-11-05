# Investigation brief

You investigate one candidate from a lane survey and return a verdict. The investigation is read-only: change no files, file no tickets.

- **Inputs**: the candidate (signature, kind, Match, counts, sample line, query, suspected code area) and its lane file.
- **Read**: `references/sematext.md` for queries, plus the files named in the steps.
- **Return**: one verdict, with any notes you propose. Whoever started the brief records them.


## Steps

1. **Start from the docs, not a codebase search.** Read the lane's Notes, then `_autofixer/repo-docs/Overview.md` (its services and edges tables show which service owns the failing path and who feeds it) and the lane's area doc, then the code they point to.
2. **Meet the bar for "sure an issue exists"**: a specific `file:line`, plus a mechanism that explains every observed field in the log. The error string must actually exist at that location, and the inputs that trigger it must be plausible given the log context. A claim that code reads, gates, silences, retries or follows a convention cites the `file:line` where it does so (for a convention, the doc line it rests on). A claim resting only on the code that writes a value, or on "the other services do it this way" without their lines, isn't verified.
3. **Check the history**: `git log` on the affected files for recent changes, such as a regression or a half-finished fix.
4. **Check for a deployment.** Find the signature's first occurrence (`sort: asc`, `limit=1`), then look for deployment events in the hours before it (`references/sematext.md`, Infra and events). If one exists and names a commit or version, read `git log <previous>..<deployed>` on the suspect paths first: a signature that appears right after a deploy most likely comes from that range.
5. **Check what is deployed**, if `_autofixer/Instructions.md` defines "Deployed version". Production can lag the default branch, so before calling something a regression, or a merged fix "not working", confirm the commit is deployed, as that section describes. Fetch the repository first, since the deployed commit may be newer than your clone; if you can't fetch, compare through the code host's API.
6. **Stop at about 40 tool calls** and return one verdict.


## Verdicts

- **Confirmed**: `file:line`, the mechanism, the impact (accounts or Apps affected), the proposed fix and how to test it, and the duplicate check result.
- **Confirmed, fold into `<KEY>`**: real, but it belongs to an existing open ticket or PR (a sibling case, the same change). Everything a Confirmed verdict holds, plus the comment to post there, with the evidence for each claim (`references/ticket.md`, Comments on existing tickets).
- **Blocked by data**: what is missing, and the log line or span that would provide it. It becomes a Diagnosability candidate.
- **Rejected**: why, what was learned, and a `Revisit if:` condition, if applicable.

Whatever the verdict, propose a one-line note for anything the next agent in this lane needs and can't get from grep or `git log`: data quirks for the lane's Notes, intentional code behaviour for the area doc's Gotchas (`references/formats.md`, Lane files). If what you learned corrects or adds to an existing ticket, even one you only read for the duplicate check, propose a comment with the evidence for each claim (`references/ticket.md`, Comments on existing tickets).
