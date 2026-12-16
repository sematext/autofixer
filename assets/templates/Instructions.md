# Autofixer instructions

Document updated for skill version: <x.y.z>
Last modified at: <Mon D YYYY>

## Repos
| Repo | Path | Role | Default branch |
|---|---|---|---|
| <this repo> | . | primary | <main> |

## Integrations
- Tracker: <tool>, project <KEY>, type <Task|Bug>, title prefix `[AF]`, parent <key or none>, assignee `{user.tracker_account}`, sprint <rule or none>, estimates <yes|no>, after the PR: <transition>, Won't Fix: <transition>, reopen: <transition>
- Ticket key pattern: `<KEY>-<number>`
- Code host: <tool>, PR title `<pattern>`, labels <list>, assignee `{user.code_host_account}`, reviewers <none>
- Branch pattern: `<pattern>`, with per-developer parts as `{user.<key>}` (e.g. `{user.branch_prefix}_<KEY>-<number>_<description>`). Commit pattern: `<pattern>`

## Owners
| Name | Tracker account |
|---|---|

## Autonomy
- Run: tickets | report
- Fix: pr | commit | branch

## Policies

## Watchlist

## Deployed version

## Style

## Agent notes
