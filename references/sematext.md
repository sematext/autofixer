# Sematext Cloud for Autofixer

How AF gets its data from Sematext Cloud: connecting the MCP server, what each data source is for, query recipes and platform quirks. Tool names are the Sematext MCP's own; use them whatever prefix your agent adds.


## Connecting the MCP server

AF needs a Sematext MCP connection to the hosted server for the account's region. The installation guide, https://sematext.com/docs/mcp/getting-started/, has the current steps for each client.

When setup offers to connect it (`references/setup.md`, Integrations):

1. Ask the user for the region (US or EU) and the account's API key. Never write the key into a repository file, a ticket or a log.
2. Fetch the guide and find the section for the client you are running in.
3. If you can change your own MCP configuration the way the guide describes (a CLI command or a config file), offer to, and do it only once the user agrees. Otherwise give the user the guide's exact steps for their client, filled in with their region's endpoint.
4. Most clients load new MCP tools only after a restart or reload. Ask the user to restart, and continue setup when invoked again.
5. Verify with `list_apps`, which returns the account's Apps.

If the guide can't be fetched, this is enough for any client that supports Streamable HTTP:

- Endpoint: `https://mcp.sematext.com/mcp` (US) or `https://mcp.eu.sematext.com/mcp` (EU)
- Header on every request: `Authorization: apiKey <key>`
- The key is under Settings > API: https://apps.sematext.com/ui/account/api (US) or https://apps.eu.sematext.com/ui/account/api (EU)


## Data sources

Every App in the account has a type (`list_apps` shows it, and its `appType` parameter filters by it). AF reads some Apps to **detect** candidates, which the lanes survey, and others to **enrich** a candidate: what the system looked like around an error, read during investigation and never surveyed on its own. `_autofixer/Sources.md` records which App plays which role.

| Source | Role | Tools | Look for |
|---|---|---|---|
| Logs | Detect, Enrich | `query_logs`, `get_log_context` | each lane's errors; the lines around an error |
| Traces | Detect, Enrich | `get_traces_overview`, `query_traces`, `get_trace` | 5xx and slow endpoints; the request path and spans behind a log error |
| Synthetics | Detect | `list_synthetics_failed_runs`, `get_synthetics_run`, `get_synthetics_availability` | failed checks, which users see first; then the `Correlate:` window into logs and traces |
| Experience (RUM) | Enrich | `list_metrics`, `query_metrics` | user-facing impact of a regression |
| Monitoring | Enrich | `list_metrics`, `list_dimensions`, `query_metrics` | resource-driven failures: heap and GC, database load, queue depth |
| Infra | Enrich | `list_events`, `get_infra_overview`, `get_network_map` | restarts, OOM kills, node drains, live connections |
| Events | Enrich | `list_events` | deployments just before a signature first appeared |
| Alerts | Enrich | `list_alert_events`, `list_alert_rules` | whether an alert fired around the error |


## Logs

**Severity.** Depending on the shipper, severity is in `level` or in `severity`, and some entries carry neither (just the raw line). Use filters that cover both fields, as the Logs pie chart in the Sematext UI does:

- Errors: `level:(error OR err OR fatal OR critical) OR severity:(error OR err OR fatal OR critical)`
- Warnings: `level:(warn OR warning OR alert) OR severity:(warn OR warning OR alert)`

The `query_logs` Level column may read only one of the two fields, so a column full of `-` can mean "the other field", not "no errors".

**Exact matches.** Metadata fields such as `kubernetes.pod_labels.app` and `container.name` can be tokenized on `-`: `kubernetes.pod_labels.app:api` then also matches `api-gateway`, and a wildcard such as `container.name:api-*` matches nothing. Many Apps have an exact-match sub-field (often `.raw`, as in `kubernetes.pod_labels.app.raw:api`). Setup checks which one each App has, and lane filters use it. A bare service name has the same problem: `api` also matches every longer name that contains it.

**Free text reaches every field.** Bare terms and quoted phrases search every indexed field, the stack trace included, while `field:value` searches one field. Two consequences:

- Each bare term expands across all fields, so a long query with many of them can fail with `too_many_nested_clauses`. Field-scoped phrases (`message:"..."`) don't expand. Groups of about five bare terms usually work.
- A `message:"..."` phrase misses lines that embed a whole object in the message; a bare phrase still matches them.
- A quoted phrase can match nothing even though the text is there, usually because the index also splits a word inside it, such as camelCase (`lastDataReceivedDate` into `last data received date`). A phrase with such a word between other words finds nothing, while the same word at either end of the phrase, or written split and lowercased inside it, matches. `*` inside a phrase is literal. Message length is not a cause. When in doubt AND the single terms, and never read a 0 from a phrase as absence.

**Counting.** The `query_logs` header reports the total number of matches, so `limit=1` counts any query without pulling rows. Terms without an operator are ANDed.

**Peeling signatures.** A signature is the message with ids, numbers, UUIDs, timestamps and hostnames normalized away. The MCP has no aggregation, so peel signatures instead: count the dominant one with `limit=1`, exclude it with `AND NOT message:"..."`, and repeat on what is left.

**First and last occurrence.** `sort: asc` and `sort: desc` with `limit=1` tell whether a signature spans 2+ days and is still recent.

**What `query_logs` doesn't show.** It returns timestamp, level, host and message only: no stack trace, no service or container name, and Host is often `-` for container logs. Free text fills the gap:

- **Exception class**: `message:"<signature>" AND SomeException` counts how many entries of a cluster carry that class. Check the lane Notes first: generic wrapper messages may already have their breakdown recorded. Otherwise start with an OR group of about five likely classes, then bisect until the counts add up to the cluster total.
- **Cause text**: quoted phrases work too (`AND "Broken pipe"`, `AND "Connection reset"`).
- **Structured attributes**: structured loggers often put the cause in an attribute (an `error` object with `error.message`, `error.type`) that the rows never show. `field:<term>` (`error.message:timeout`) works where the App maps the field and silently matches nothing where it doesn't; bare terms reach attributes either way; `_exists_:<field>` tests presence. Check once per App which form works, note it in `Sources.md`, and bisect causes with that form.
- **Service**: filter on the lane's exact-match service field, never on a tokenized field or a bare name.
- Wildcards on class names (`*Controller*`) are unreliable, because fully qualified class names tokenize as one long term. Stack traces of failures while writing a response often lack the frame that handled the request.
- **Request path**: `query_traces` with `minDuration` around the error's timestamp, then `get_trace`, often pins the endpoint to the second.

**Context.** `get_log_context` returns the lines around one entry. `fullMessage: true` shows the whole message, such as a full SQL query.


## Traces

- **Slow endpoints**: `get_traces_overview` over 24h, then its Top Slow Endpoints table. Drill in with `query_traces` (`minDuration`) and `get_trace` for the span breakdown. This is the source for latency problems where nothing is logged as an error.
- **5xx**: `query_traces` with `responseStatus: ["serverError"]`. Ignore the overview's per-service error rates for this: they include 4xx, so a service that rejects bad client requests looks Critical.
- **Error spans**: `get_trace` shows the exception attributes of error spans inline.
- **Windows**: on busy Apps, keep `query_traces` windows at 1h or less, since wide windows can time out.
- **Span names**: some services name spans by HTTP method only (`GET`). Get the path from an access log or another App listed in `Sources.md`.


## Infra and events

- **Starts and stops before a burst**: before reading code, check `list_events` for container starts and stops (`Started container`, `Stopping container`, `Pod evicted`) around the first line of an error burst. A burst within a minute after a start points at startup ordering (a race on first use, a cache not yet warmed, a dependency not ready); one in the seconds after a stop points at shutdown ordering (a resource closed while work is still in flight, a final flush that never runs). Both are code defects even though an infra event triggers them.
- **Reading `list_events`**: it lists Warning events before the rest and can repeat an event, so filter with `query` and order what you read by timestamp, not by position in the list. Kubernetes events carry the object in `kubernetes.name` (plus `kubernetes.kind`, `kubernetes.reason`, `kubernetes.namespace`, `kubernetes.node`), so `kubernetes.name.raw:<workload>*` selects a workload and its pods; prefer such field-scoped terms, since several bare terms ORed together can fail with `too_many_nested_clauses`.
- **Restarts and drains**: on Kubernetes, a minute-long burst of `connection refused` or `context canceled` against one service is usually a node drain or a restart, not a bug, and single-replica services show it most. Confirm with `list_events` on the Infra App (`eventType: ["infra"]`, `query: "drain"`; look for events like `Pod evicted due to node drain`). Whether the caller handles the blip correctly is still a Resilience question (`references/survey.md`).
- **OOM kills**: infra events titled `<process> process terminated by OOM killer` (the process name is cut to 15 characters). `Back-off restarting failed container` marks a crash loop. Container memory is `container.memory.usage` and `container.memory.limit`, by `container.name`.
- **Deployments**: `list_events` with `eventType: ["deployment"]`. Event types are free-form; when a type filter matches nothing, `list_events` lists the types that exist. A deployment just before a signature first appeared narrows the cause to that deploy's changes (`references/investigate.md`).
- **Live connections**: `get_network_map` shows which services talk to which, but only as a live 5-minute snapshot, never the past.


## Synthetics

- `list_synthetics_failed_runs` over the survey window lists failing monitors, with error strings per monitor and clusters of monitors that failed together. A failure there is one users would see.
- `get_synthetics_availability` separates "the site is down" from "one location can't reach it". A single failing location usually points to the network, not the code.
- `get_synthetics_run` gives one run in full, plus a `Correlate:` window that pastes into `query_logs` and `query_traces`. Nothing in Sematext links a Synthetics App to the Logs or Traces App of the same service, so `Sources.md` records which belong together.
- A product can be monitored from another account or region, so that an outage can't silence its own checks. `Sources.md` says where each Synthetics App lives and which account to read it from.


## Metrics

`list_metrics` and `list_dimensions` discover metric names and tags; `query_metrics` returns timeseries or summaries for several metrics in one call. Custom metrics an application sends may not show up in `list_metrics`; query them by the exact name from the code that emits them.

- **Duplicate writes**: the `count` aggregation counts data points per bucket, not events. A series that reports once per interval and shows more points than intervals (120 per hour for a once-a-minute metric) is being written twice, which exposes duplicate inserts or double reporting.


## Platform quirks

- **Daily limits**: an App that reaches its daily volume limit stops ingesting until the limit resets, so its data is missing for the rest of that day. For an error inside such a gap, say the data was never ingested instead of concluding nothing happened.
- **Retention** differs per App (`list_apps` shows it). A 7-day survey needs at least 7 days of retention.


## What AF needs from the account

Setup reports what is missing, using this list:

- Logs with a severity field and a field naming the service, for lanes and the error filter.
- Traces (OpenTelemetry), for slow endpoints, 5xx and request paths.
- Deployment events that carry the commit or version, so a regression narrows to one deploy.
- Infra monitoring (the Sematext Agent), for restarts, OOM kills and node drains.
- Synthetics monitors on the endpoints users depend on.

Most accounts will only have some of the App types described, so the full picture will likely be incomplete due to missing observability data. If you feel that troubleshooting could have been more efficient or accurate with App types that aren't present on the user's account, make a mention of it at the bottom of the run report.