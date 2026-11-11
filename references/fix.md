# Fix mode

One ticket per session, started from the ticket alone ("fix PROJ-123"), with one branch and one PR per ticket. Preflight (`SKILL.md`) runs first.

Read, in this order: the ticket (from the tracker, or `_autofixer/tickets/<KEY>.md`) with its Implementation notes first; its Ticketed entry in `_autofixer/lanes/`; `_autofixer/Instructions.md`; Build and test in `_autofixer/repo-docs/Overview.md`.


## Steps

1. **Check the notes against the current default branch**, since the code may have moved since the run. Query the Sematext MCP only for what the notes don't settle (`references/sematext.md`). Anything new you learn goes into the lane's Notes or the area doc's Gotchas (`references/formats.md`, Lane files).
2. **Branch** from the freshly fetched default branch, named by the branch pattern in `Instructions.md`. A branch created from the remote branch tracks it, so unset the upstream (`git branch --unset-upstream`) and always push with the branch name spelled out.
3. **List every caller** of the code you will touch, and what each one feeds it, before changing behavior.
4. **Write the failing test first** wherever the code has a test harness. Run it against the current code and confirm it fails for the intended reason. Then write the minimal fix and run the lint and tests from Build and test.
5. **Keep to the ticket.** Follow the repository's existing style and the Style section of `Instructions.md`. Unless it says otherwise, comments are 1-2 lines at most, and code, comments and tests never contain ticket numbers or dates. Other issues you find get their own tickets and branches unless they are trivial. Before writing a database migration, ask whether the fix really needs one.
6. **Review the diff** before pushing and opening the PR: in a fresh context if you can delegate (a reviewer that sees only the diff and the ticket), otherwise as a checklist pass of your own over callers, tests, style and scope. Fix or explicitly rebut each finding.
7. **Commit** with the commit pattern from `Instructions.md`. Stage only the files this fix changed, never everything, since `_autofixer/` may hold a run's uncommitted changes.
8. **Push and open the PR** as far as Autonomy in `Instructions.md` allows (branch only, commit, or PR), with the PR title, labels, assignee and reviewers it names. The body covers the evidence, root cause, fix and testing, the review's findings and how each was handled, and links the ticket. Keep sensitive user identifiers out of PRs and commits. Without a code host, put the PR description into the ticket instead.
9. **Update the ticket** once the PR is open, as `Instructions.md` says. Comment on it only when the fix ended up different from what the ticket describes.
10. **Close out.** Set the Ticketed entry's status to `Done: <what the fix changes>`, with no PR number or review state (`references/formats.md`, Lane files). Add the PR to the Tickets section of the run log that filed the ticket if that log is on this machine. Report the PR and the review's findings. Switch the checkout back to the default branch, so the next preflight doesn't stop on a feature branch.
