"""Tests for scripts/census.py. Run: python3 dev/census_test.py"""
import contextlib
import io
import pathlib
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True  # keep __pycache__ out of the skill's scripts/
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import census  # noqa: E402

E = "level:error"
END = "2026-03-10T12:00:00Z"

API = """# Lane: api

- Services: `api`
- Code: `api/`
- Logs: Prod.Logs (11, main account) and Stage.Logs (12), same filter: `service.raw:api`
- Traces: not instrumented


## Noise
- `client went away` | Match: `message:"client went away"` | 7d: Stage.Logs 1,181 | expected | 2026-03-01
- `token unknown` | Match: `message:"token unknown"` | 7d: Prod.Logs 88, Stage.Logs 0 | expected | 2026-03-01
- `sweep, 2026-03-02` | Match: `(@timestamp:["2026-03-02T10:00:00Z" TO "2026-03-02T11:00:00Z"] AND status:400)` | one burst | 2026-03-02
- `rejected with 400` | Match: `message:"rejected with 400"` (INFO) | 7d: Prod.Logs 50 | logged on purpose | 2026-03-01
- `cache miss` | Match: `message:"cache miss"` (untested) | 7d: Prod.Logs 5 | harmless | 2026-03-01 | See: worker
- `slow ping` | Match: `message:"slow ping"` (warn) | 7d: Prod.Logs 10 | expected | 2026-03-01


## Rejected
- `pool exhausted` | Match: `message:"pool exhausted"` | rare | 2026-03-01 | Revisit if: seen on 2+ days


## Known issues
- `slow export` | Kind: Latency | Match: `message:"slow export"` | Value: low | Cost: high | 2026-03-01 | Revisit if: 100/7d


## Ticketed
- PROJ-1 - `double insert` | Kind: Resilience | Match: - (no log signature) | To Do | 2026-03-01
- PROJ-2 - `nil config` | Kind: Bug | Match: `message:"nil config"` | To Do | 2026-03-01


## Notes
- `message:"not an entry"` is a note, not an entry
"""

DB = """# Lane: db

- Services: database
- Logs: Prod.DB.Logs (13), the whole App; severity is in `severity`


## Noise
- `lock wait` | Match: `message:"lock wait"` | busy hours | 2026-03-01


## Rejected


## Known issues


## Ticketed


## Notes
"""

WORKER = """# Lane: worker

- Logs: Prod.Logs (11), filter: `service.raw:worker`


## Noise


## Rejected


## Known issues


## Ticketed


## Notes
"""

SHORTLIST = """- `deadlock on save` | Lane: api | Kind: Bug | Match: `message:"deadlock on save"` | 3/7d | 2026-03-01
- `queue full` | Lane: worker | Kind: Bug | Match: `message:"queue full"` | 9/7d | 2026-03-01
- `stuck export` | Lane: api | Kind: Bug | Match: `message:"stuck export"` | 2/7d | 2026-03-01 | Blocked by: PROJ-9 | Unblocks when: `message:"export input"`
"""


def K(lane, fragment):
    return census.noise_key(lane, fragment)


class Layer(unittest.TestCase):
    def layer(self, **lanes):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = pathlib.Path(tmp.name)
        (root / "lanes").mkdir()
        (root / "local").mkdir()
        (root / "local" / "shortlist.md").write_text(SHORTLIST)
        for name, text in lanes.items():
            (root / "lanes" / f"{name}.md").write_bytes(text.encode())
        return root


def lane_agg(body, lane):
    return body["aggs"]["errors"]["aggs"][lane]


def chain(body, lane):
    """The lane's residual as the queries along its chain of nested filter aggregations."""
    agg = lane_agg(body, lane)["aggs"]
    name, node = next((k, v) for k, v in agg.items() if " residual" in k)
    out = [node["filter"]["query_string"]["query"]]
    while node.get("aggs"):
        name, node = next(iter(node["aggs"].items()))
        out.append(node["filter"]["query_string"]["query"])
    assert name == f"{lane} residual", name
    return out


def noise(body, lane):
    aggs = lane_agg(body, lane)["aggs"]
    if f"{lane} noise" not in aggs:
        return {}
    return {k: v["query_string"]["query"] for k, v in aggs[f"{lane} noise"]["filters"]["filters"].items()}


def top_filters(body, name):
    return {k: v["query_string"]["query"] for k, v in body["aggs"][name]["filters"]["filters"].items()}


def synthetic_output(body, n=7):
    """An output in search_logs' compact form with every aggregation and bucket counted n."""
    lines = []

    def walk(aggs, depth):
        for name, agg in aggs.items():
            if "filters" in agg:
                lines.append("  " * depth + f"{name} ({len(agg['filters']['filters'])} buckets):")
                lines.extend("  " * (depth + 1) + f"{k}: {n}" for k in agg["filters"]["filters"])
            else:
                lines.append("  " * depth + f"{name}: {n}")
                walk(agg.get("aggs", {}), depth + 1)
    walk(body["aggs"], 0)
    return "\n".join(lines) + "\n"


class Body(Layer):
    def setUp(self):
        self.af = self.layer(api=API, db=DB, worker=WORKER)
        self.body = census.build_body(self.af, "Prod.Logs", E, END)

    def test_error_filter_wraps_one_filter_per_lane(self):
        errors = self.body["aggs"]["errors"]
        self.assertEqual(errors["filter"]["query_string"]["query"], E)
        self.assertEqual(set(errors["aggs"]), {"api", "worker"})
        self.assertEqual(lane_agg(self.body, "api")["filter"]["query_string"]["query"], "service.raw:api")

    def test_every_query_ands_bare_terms(self):
        def walk(node):
            if isinstance(node, dict):
                if "query_string" in node:
                    self.assertEqual(node["query_string"]["default_operator"], "AND")
                for v in node.values():
                    walk(v)
        walk(self.body)

    def test_residual_nots_every_classified_match_and_own_shortlist(self):
        (q,) = chain(self.body, "api")
        self.assertTrue(q.startswith("NOT ("))
        for m in ['message:"client went away"', 'message:"token unknown"', 'message:"cache miss"',
                  'message:"pool exhausted"', 'message:"slow export"', 'message:"nil config"',
                  'message:"deadlock on save"', 'message:"stuck export"', "status:400)"]:
            self.assertIn(m, q)
        for m in ["rejected with 400", "slow ping", "queue full", "not an entry", "no log signature", "export input"]:
            self.assertNotIn(m, q)

    def test_lane_without_entries_nots_its_shortlist(self):
        self.assertEqual(chain(self.body, "worker"), ['NOT (message:"queue full")'])
        self.assertNotIn("worker noise", lane_agg(self.body, "worker")["aggs"])

    def test_noise_keys_are_content_keys_and_skip_time_boxed(self):
        self.assertEqual(noise(self.body, "api"), {
            K("api", 'message:"client went away"'): 'message:"client went away"',
            K("api", 'message:"token unknown"'): 'message:"token unknown"',
            K("api", 'message:"cache miss"'): 'message:"cache miss"'})
        self.assertRegex(K("api", "x"), r"^api noise [0-9a-f]{8}$")

    def test_info_and_warn_noise_counted_outside_the_error_filter(self):
        self.assertEqual(top_filters(self.body, "outside"), {
            K("api", 'message:"rejected with 400"'): '(service.raw:api) AND (message:"rejected with 400")',
            K("api", 'message:"slow ping"'): '(service.raw:api) AND (message:"slow ping")'})

    def test_lane_filters_over_the_last_24h(self):
        self.assertEqual(top_filters(self.body, "lanes")["api 24h"],
                         '(service.raw:api) AND @timestamp:["2026-03-09T12:00:00Z" TO "2026-03-10T12:00:00Z"]')

    def test_whole_app_lane(self):
        body = census.build_body(self.af, "Prod.DB.Logs", E, END)
        self.assertEqual(lane_agg(body, "db")["filter"]["query_string"]["query"], "*:*")
        self.assertEqual(chain(body, "db"), ['NOT (message:"lock wait")'])
        self.assertNotIn("outside", body["aggs"])

    def test_whole_app_wording_is_case_insensitive_and_ignores_error_filter_prose(self):
        db = DB.replace("the whole App; severity is in `severity`", "the Whole app; its error filter: `status:500`")
        body = census.build_body(self.layer(db=db), "Prod.DB.Logs", E, END)
        self.assertEqual(lane_agg(body, "db")["filter"]["query_string"]["query"], "*:*")

    def test_logs_line_without_a_filter_is_an_error(self):
        af = self.layer(bad=WORKER.replace("filter: `service.raw:worker`", "`service.raw:worker`"))
        with self.assertRaises(SystemExit):
            census.build_body(af, "Prod.Logs", E, END)

    def test_lane_name_with_a_space_is_an_error(self):
        with self.assertRaises(SystemExit):
            census.build_body(self.layer(**{"two words": WORKER}), "Prod.Logs", E, END)

    def test_app_name_matches_whole_names_only(self):
        with self.assertRaises(SystemExit):
            census.build_body(self.af, "Prod", E, END)

    def test_bad_end_time_is_an_error(self):
        with self.assertRaises(SystemExit):
            census.build_body(self.af, "Prod.Logs", E, "yesterday")

    def test_bare_terms(self):
        self.assertEqual(census.bare_terms('message:"a b" AND "c d" AND NOT x AND f.raw:(y OR "z w") AND p:\\/a\\/* AND n:[1 TO 2]'), 2)
        self.assertEqual(census.bare_terms('(message:"a" OR message:"b") AND NOT ("c" OR d)'), 2)
        # a colon inside a bare phrase doesn't make it field-scoped
        self.assertEqual(census.bare_terms('StorageKafka AND ("Not coordinator" OR "rdk:ERROR" OR "rdk:FAIL")'), 4)
        self.assertEqual(census.bare_terms('"timeout:" AND foo AND bar'), 3)
        self.assertEqual(census.bare_terms('"a:" OR b OR c OR d OR e OR f OR g OR message:"z"'), 7)
        self.assertEqual(census.bare_terms('message:"slow click house"~1 AND "x y"~1'), 1)

    def test_long_residual_is_a_chain_of_bounded_filters(self):
        entries = "".join(f'- `s{i}` | Match: `message:"m{i}" AND "cause {i}" AND w{i}` | 7d: Prod.Logs 1 | why | 2026-03-01\n'
                          for i in range(7))
        af = self.layer(busy=WORKER.replace("## Noise\n", "## Noise\n" + entries))
        body = census.build_body(af, "Prod.Logs", E, END, bare=4)
        queries = chain(body, "busy")
        self.assertEqual(len(queries), 4)
        for q in queries:
            self.assertTrue(q.startswith("NOT ("))
            self.assertLessEqual(census.bare_terms(q), 4)
        for i in range(7):
            self.assertEqual(sum(q.count(f'"m{i}"') for q in queries), 1)

    def test_one_match_over_the_limit_is_warned_about(self):
        big = '- `big` | Match: `"a b" OR c OR d OR e OR f OR g` (WARN) | 7d: Prod.Logs 1 | why | 2026-03-01\n'
        af = self.layer(busy=WORKER.replace("## Noise\n", "## Noise\n" + big))
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            census.build_body(af, "Prod.Logs", E, END)
        self.assertIn("busy: 6 bare terms", err.getvalue())

    def test_duplicate_matches_are_notted_once(self):
        dup = '- PROJ-3 - `nil config again` | Kind: Bug | Match: `message:"nil config"` | To Do | 2026-03-01\n'
        af = self.layer(api=API.replace("## Notes", dup + "\n## Notes"))
        (q,) = chain(census.build_body(af, "Prod.Logs", E, END), "api")
        self.assertEqual(q.count('"nil config"'), 1)


def output():
    k = lambda m: K("api", f'message:"{m}"')  # noqa: E731
    return f"""Matched: 1,000,000 total (every line in the window: the body has no query) in X -> Y

Aggregations:
errors: 9,999
  api: 5,000
    api noise (3 buckets):
      {k("client went away")}: 3,000
      {k("token unknown")}: 880
      {k("cache miss")}: 1,200
    api residual part 1: 30  api residual=17
  worker: 400  worker residual=0
lanes (2 buckets):
  api 24h: 4,100
  worker 24h: 0
outside (2 buckets):
  {k("rejected with 400")}: 499
  {k("slow ping")}: 12
"""


class Read(Layer):
    def setUp(self):
        self.af = self.layer(api=API, db=DB, worker=WORKER)

    def test_parse_output_forms(self):
        # nested filters: one line per link, the leaf inlined
        counts = census.parse_output("errors: 412\n  web residual part 1: 14\n    web residual part 2: 14\n"
                                     "      web residual part 3: 1  web residual=1\n")
        self.assertEqual(counts, {"web residual": 1})
        # leaf filters packed onto their parent's line, one space apart
        counts = census.parse_output("errors: 412  api residual=1 metrics-api residual=0 billing residual=1,012\n")
        self.assertEqual(counts, {"api residual": 1, "metrics-api residual": 0, "billing residual": 1012})
        counts = census.parse_output(output())
        self.assertEqual(counts[K("api", 'message:"client went away"')], 3000)
        self.assertEqual(counts["worker 24h"], 0)
        self.assertNotIn("errors", counts)

    def test_every_key_the_body_writes_is_read_back(self):
        body = census.build_body(self.af, "Prod.Logs", E, END, bare=1)
        report = census.read(self.af, "Prod.Logs", synthetic_output(body), write=False)
        self.assertNotIn("Missing", report)
        self.assertIn("  api: 7\n  worker: 7\n", report)

    def test_report(self):
        report = census.read(self.af, "Prod.Logs", output(), write=False)
        self.assertIn("api: 17", report)
        self.assertIn("worker: 0", report)
        self.assertRegex(report, r"No line in the last 24h.*\n  worker")
        # 88 -> 880 is exactly 10x and >= 100
        self.assertIn("`token unknown` | Prod.Logs 88 -> 880", report)
        # 50 -> 499 is under 10x
        self.assertNotIn("rejected with 400` |", report)
        # 5 -> 1,200 grew, though the entry is a copy
        self.assertIn("`cache miss` | Prod.Logs 5 -> 1,200", report)

    def test_growth_needs_both_the_ratio_and_the_floor(self):
        self.assertTrue(census.grown(0, 100))
        self.assertFalse(census.grown(0, 99))
        self.assertFalse(census.grown(20, 199))
        self.assertTrue(census.grown(20, 200))

    def test_missing_baseline_reported_not_compared(self):
        report = census.read(self.af, "Prod.Logs", output(), write=False)
        self.assertIn("`client went away`", report.split("No baseline")[1])
        self.assertNotIn("client went away` |", report.split("No baseline")[0])

    def test_write_fills_only_missing_baselines_and_keeps_existing_text(self):
        worker = (self.af / "lanes" / "worker.md").read_bytes()
        census.read(self.af, "Prod.Logs", output(), write=True)
        lines = (self.af / "lanes" / "api.md").read_text().splitlines()
        self.assertIn('- `client went away` | Match: `message:"client went away"` | 7d: Stage.Logs 1,181, Prod.Logs 3000 | expected | 2026-03-01', lines)
        # an existing baseline is never refreshed by the census
        self.assertIn('- `token unknown` | Match: `message:"token unknown"` | 7d: Prod.Logs 88, Stage.Logs 0 | expected | 2026-03-01', lines)
        changed = [a for a, b in zip(API.splitlines(), lines) if a != b]
        self.assertEqual(len(changed), 1)
        self.assertEqual(len(API.splitlines()), len(lines))
        self.assertEqual((self.af / "lanes" / "worker.md").read_bytes(), worker)

    def test_write_keeps_crlf_and_leaves_unchanged_files_alone(self):
        af = self.layer(api=API.replace("\n", "\r\n"), worker=WORKER.replace("\n", "\r\n") + "\f")
        worker = (af / "lanes" / "worker.md").read_bytes()
        census.read(af, "Prod.Logs", output(), write=True)
        api = (af / "lanes" / "api.md").read_bytes()
        self.assertEqual(api.count(b"\r\n"), API.count("\n"))
        self.assertIn(b"7d: Stage.Logs 1,181, Prod.Logs 3000 | expected", api)
        self.assertEqual((af / "lanes" / "worker.md").read_bytes(), worker)

    def test_unreadable_7d_field_is_reported_and_left_alone(self):
        bad = API.replace("7d: Prod.Logs 88, Stage.Logs 0", "7d: Prod.Logs 88; Stage.Logs 0")
        af = self.layer(api=bad, worker=WORKER)
        report = census.read(af, "Prod.Logs", output(), write=True)
        self.assertIn("Unreadable 7d field", report)
        self.assertIn("7d: Prod.Logs 88; Stage.Logs 0 |", (af / "lanes" / "api.md").read_text())
        self.assertNotIn("`token unknown` | Prod.Logs", report.split("No baseline")[0])

    def test_with_baseline_inserts_after_the_match_suffix(self):
        line = '- `x` | Match: `message:"x"` (untested) | why | 2026-03-01'
        self.assertEqual(census.with_baseline(line, "Prod.Logs", 7),
                         '- `x` | Match: `message:"x"` (untested) | 7d: Prod.Logs 7 | why | 2026-03-01')

    def test_missing_keys_are_reported(self):
        gone = K("api", 'message:"cache miss"')
        report = census.read(self.af, "Prod.Logs", output().replace(f"      {gone}: 1,200\n", ""), write=False)
        self.assertIn(f"Missing from the output: {gone}", report)


if __name__ == "__main__":
    unittest.main()
