# Fix mode

One ticket per session, started from the ticket alone ("fix PROJ-123"), with one branch and one PR per ticket. Preflight (`SKILL.md`) runs first.

Read, in this order: the ticket (from the tracker, or `_autofixer/tickets/<KEY>.md`) with its Implementation notes first; its Ticketed entry in `_autofixer/lanes/`; `_autofixer/Instructions.md`; Build and test in `_autofixer/repo-docs/Overview.md`.


## Steps

1. **Check the notes against the current default branch**, since the code may have moved since the run. Query the Sematext MCP only for what the notes don't settle (`references/sematext.md`). Anything new you learn goes into the lane's Notes or the area doc's Gotchas (`references/formats.md`, Lane files).
2. **Check that it is still worth fixing**, before branching (`references/investigate.md`, Value). Count the ticket's Match over the 7 and the 30 days to now, as absolute times, and longer if it is rarer than that; without the Sematext MCP, take the ticket's counts and say so. Judge the cost from what the fix needs now that step 1 has read the code, and compare both with the ticket's Impact and value line. If the result is Low impact with a Costly fix, and the ticket didn't already say so, stop as Won't Fix (below). Build it anyway when a human already decided: the ticket says so (a known issue filed on request), it was reopened after an earlier Won't Fix, or the user said "fix <KEY> anyway" (reopen the ticket first with the reopen transition from Integrations if it is closed). A ticket without a value line gets one estimate, under the same rule.
3. **Take the ticket and branch.** If the ticket is assigned to someone else, reassign it to `{user.tracker_account}`, since whoever fixes it owns it now. Then branch from the freshly fetched default branch, named by the branch pattern in `Instructions.md`. A branch created from the remote branch tracks it, so unset the upstream (`git branch --unset-upstream`) and always push with the branch name spelled out.
4. **List every caller** of the code you will touch, and what each one feeds it, before changing behavior.
5. **Write the failing test first** wherever the code has a test harness. Run it against the current code and confirm it fails for the intended reason. Then write the minimal fix and run the lint and tests from Build and test.
6. **Keep to the ticket.** Follow the repository's existing style and the Style section of `Instructions.md`. Unless it says otherwise, comments are 1-2 lines at most, and code, comments and tests never contain ticket numbers or dates. Other issues you find get their own tickets and branches unless they are trivial. Before writing a database migration, check whether the fix really needs one. If the fix turns out to need a Costly part that step 2 didn't know about (a migration, code in another repository, a manual step in production), redo step 2 with that cost.
7. **Review the diff** before pushing and opening the PR: in a fresh context if you can delegate (a reasoning brief, `SKILL.md` Ground rules, that sees only the diff and the ticket), otherwise as a checklist pass of your own over callers, tests, style and scope. Fix or explicitly rebut each finding.
8. **Commit** with the commit pattern from `Instructions.md`. Stage only the files this fix changed, never everything, since `_autofixer/` may hold a run's uncommitted changes.
9. **Push and open the PR** as far as Autonomy in `Instructions.md` allows (branch only, commit, or PR), with the PR title, labels, assignee and reviewers it names. The body covers the evidence, root cause, fix and testing, the review's findings and how each was handled, and links the ticket. Keep sensitive user identifiers out of PRs and commits. Without a code host, put the PR description into the ticket instead.
10. **Update the ticket** once the PR is open, as `Instructions.md` says. Comment on it only when the fix ended up different from what the ticket describes.
11. **Close out.** Set the Ticketed entry's status to `Done: <what the fix changes>`, with no PR number or review state (`references/formats.md`, Lane files). Add the PR to the Tickets section of the run log that filed the ticket if that log is on this machine. Report the PR and the review's findings. Switch the checkout back to the default branch, so the next preflight doesn't stop on a feature branch.


## Stopping as Won't Fix

The fix would cost far more than it saves, so don't build it. Fix mode asks no questions, so it settles the ticket itself and leaves the call open to the user in the report. When Autonomy in `Instructions.md` lets AF write tickets (Run: tickets) and the ticket's title carries AF's prefix:

1. **Comment on the ticket**, opening with where it comes from (an AF fix session and its date): the current counts with their query and time range, the blast radius per hit, the cost and what makes it Costly, and a `Revisit if:` (`references/investigate.md`, Value).
2. **Close it** with the Won't Fix transition from Integrations in `Instructions.md`. A Markdown ticket gets `Status: Won't Fix` and the comment as a closing section.
3. **Update the lane**: its Ticketed status becomes `Won't Fix: <why, with the numbers>; revisit if <condition>` (`references/formats.md`, Lane files).

Otherwise leave the ticket and the lane alone: the report carries the recommendation. Then, either way:

4. **Clean up**: discard this session's uncommitted changes outside `_autofixer/`, switch back to the default branch, and delete any branch this session created that was never pushed.
5. **Report it first**: closed or only recommended as Won't Fix, the numbers, the cost, the lane change with a suggested commit message, and that "fix <KEY> anyway" builds it regardless.
