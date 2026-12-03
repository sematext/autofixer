#!/usr/bin/env python3
"""Census of one Logs App from the lane files: one search_logs body, and a reader for its output.

  census.py body --app <name> --error-filter <query> --end <ISO time, UTC>
  census.py read --app <name> --output <saved search_logs output> [--write]

Run both from the repository root (or pass --af <path to _autofixer>). See references/run.md, Phase 1.
"""
import argparse
import datetime as dt
import json
import pathlib
import re
import sys
import zlib

GROWTH, FLOOR, BARE = 10, 100, 5
SECTIONS = ("Noise", "Rejected", "Known issues", "Ticketed")
MATCH = re.compile(r"Match: `([^`]+)`((?: \([^)]*\))*)")
OUTSIDE = re.compile(r"\((?:INFO|WARN)\b", re.I)
BASELINE = re.compile(r" \| 7d: ([^|]*?)(?= \|)")
PAIR = re.compile(r"([^;,|]+?) (\d[\d,]*)")
# search_logs prints "key: n" per line, and nested filter aggregations inline as "key=n"
KEY = re.compile(r"(?:^|\s)(\S+ (?:residual|24h|noise [0-9a-f]{8}))(?:: |=)(\d[\d,]*)(?=\s|$)")
PHRASE = r'"(?:\\.|[^"\\])*"(?:~\d*)?'
TOKEN = re.compile(rf'(?P<scoped>[\w.@-]+:(?:{PHRASE}|\((?:[^()]|\([^()]*\))*\)|[\[{{][^\]}}]*[\]}}]|(?:\\.|[^\s()"])+))'
                   rf'|(?P<phrase>{PHRASE})|(?P<word>(?:\\.|[^\s()"])+)')


def named(app, text):
    return re.search(rf"(?<![\w.-]){re.escape(app)}(?![\w.-])", text)


class Lane:
    def __init__(self, path, app):
        self.name, self.path = path.stem, path
        with open(path, encoding="utf-8", newline="") as f:
            self.text = f.read()
        self.lines = self.text.split("\n")
        self.logs = next((l for l in self.lines if l.startswith("- Logs:")), "")
        self.reads = bool(named(app, self.logs))
        if not self.reads:
            return
        if re.search(r"\s", self.name):
            sys.exit(f"{path}: lane file names can't contain spaces")
        f = re.search(r"(?<!error )\bfilter: `([^`]+)`", self.logs, re.I)
        if f:
            self.filter = f.group(1)
        elif re.search(r"\bwhole app\b", self.logs, re.I):
            self.filter = "*:*"
        else:
            sys.exit(f"{path}: the Logs line has neither filter: `<query>` nor 'the whole App'")
        self.entries, section = {}, None
        for i, line in enumerate(self.lines):
            if line.startswith("## "):
                section = line[3:].strip()
            elif section in SECTIONS and line.startswith("- "):
                self.entries.setdefault(section, []).append(i)

    def write(self):
        text = "\n".join(self.lines)
        if text != self.text:
            with open(self.path, "w", encoding="utf-8", newline="") as f:
                f.write(text)


def match(line):
    """(fragment, outside the error filter, time-boxed), or None for an entry without a query."""
    m = MATCH.search(line)
    if not m:
        return None
    return m.group(1), bool(OUTSIDE.search(m.group(2))), "@timestamp:" in m.group(1)


def baselines(line, logs=None):
    """The entry's baselines by App; None when the 7d field can't be read (or names an App the lane doesn't read)."""
    m = BASELINE.search(line)
    if not m:
        return {}
    out = {}
    for part in re.split(r",\s+(?=\D)", m.group(1).strip()):
        p = PAIR.fullmatch(part)
        if not p or (logs is not None and not named(p.group(1), logs)):
            return None
        out[p.group(1)] = int(p.group(2).replace(",", ""))
    return out


def with_baseline(line, app, count):
    """The entry with a baseline added for an App it has none for; existing baselines keep their text."""
    m = BASELINE.search(line)
    if m:
        return line[:m.end()] + f", {app} {count}" + line[m.end():]
    m = MATCH.search(line)
    return line[:m.end()] + f" | 7d: {app} {count}" + line[m.end():]


def grown(base, count):
    return count >= FLOOR and count >= GROWTH * base


def signature(line):
    return line[2:].split(" | Match:")[0]


def noise_key(lane, fragment):
    return f"{lane} noise {zlib.crc32(fragment.encode()):08x}"


def bare_terms(query):
    """Terms and phrases with no field, which OpenSearch expands across every field of the App."""
    return sum(1 for m in TOKEN.finditer(query)
               if m["phrase"] or (m["word"] and m["word"] not in ("AND", "OR", "NOT")))


def chunks(fragments, bare):
    """Split NOT fragments into groups of at most `bare` bare terms, so no one query hits the clause limit."""
    out = [[]]
    for f in fragments:
        n = sum(bare_terms(g) for g in out[-1])
        if out[-1] and n + bare_terms(f) > bare:
            out.append([])
        out[-1].append(f)
    return out


def plan(af, app):
    """Every lane reading app, with its residual NOTs and its counted Noise entries."""
    lanes = [Lane(p, app) for p in sorted((af / "lanes").glob("*.md"))]
    lanes = [l for l in lanes if l.reads]
    if not lanes:
        sys.exit(f"no lane file in {af / 'lanes'} names the App {app} on its Logs line")
    short = af / "local" / "shortlist.md"
    short = short.read_text(encoding="utf-8").splitlines() if short.exists() else []
    for lane in lanes:
        own = [l for l in short if re.search(rf"\| Lane: {re.escape(lane.name)} \|", l)]
        classified = [lane.lines[i] for idx in lane.entries.values() for i in idx] + own
        lane.nots = list(dict.fromkeys(m[0] for m in map(match, classified) if m and not m[1]))
        lane.noise = []
        for i in lane.entries.get("Noise", []):
            m = match(lane.lines[i])
            if m and not m[2]:
                lane.noise.append((noise_key(lane.name, m[0]), i, m[0], m[1]))
    return lanes


def qs(query):
    return {"query_string": {"query": query, "default_operator": "AND"}}


def utc(value):
    try:
        t = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        sys.exit(f"--end must be an ISO time such as 2026-03-10T12:00:00Z, not {value!r}")
    return t.replace(tzinfo=t.tzinfo or dt.timezone.utc).astimezone(dt.timezone.utc)


def stamp(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def residual(lane, bare):
    """The lane's residual as nested filter aggregations, which AND together, named <lane> residual at the end."""
    parts = chunks(lane.nots, bare)
    agg = None
    for i, part in reversed(list(enumerate(parts, 1))):
        name = f"{lane.name} residual" if i == len(parts) else f"{lane.name} residual part {i}"
        node = {"filter": qs(" AND ".join(f"NOT ({n})" for n in part) or "*:*")}
        if agg:
            node["aggs"] = dict([agg])
        agg = (name, node)
    return agg


def build_body(af, app, error_filter, end, bare=BARE):
    lanes, end = plan(af, app), utc(end)
    day = f'@timestamp:["{stamp(end - dt.timedelta(days=1))}" TO "{stamp(end)}"]'
    errors, outside = {}, {}
    for lane in lanes:
        aggs = dict([residual(lane, bare)])
        inside = {key: qs(f) for key, _, f, out in lane.noise if not out}
        if inside:
            aggs[f"{lane.name} noise"] = {"filters": {"filters": inside}}
        errors[lane.name] = {"filter": qs(lane.filter), "aggs": aggs}
        outside.update({key: qs(f"({lane.filter}) AND ({f})") for key, _, f, out in lane.noise if out})
        for f in dict.fromkeys(lane.nots + [n[2] for n in lane.noise]):
            if bare_terms(f) > bare:
                print(f"warning: {lane.name}: {bare_terms(f)} bare terms in one Match can't be split and may hit "
                      f"too_many_nested_clauses: {f}", file=sys.stderr)
    aggs = {"lanes": {"filters": {"filters": {f"{l.name} 24h": qs(f"({l.filter}) AND {day}") for l in lanes}}},
            "errors": {"filter": qs(error_filter), "aggs": errors}}
    if outside:
        aggs["outside"] = {"filters": {"filters": outside}}
    return {"size": 0, "aggs": aggs}


def parse_output(text):
    """Counts by key from search_logs' compact output."""
    return {m.group(1): int(m.group(2).replace(",", "")) for m in KEY.finditer(text)}


def read(af, app, text, write):
    counts, lanes = parse_output(text), plan(af, app)
    missing, broken, grew, unset, unreadable = [], [], [], [], []
    out = [f"Census of {app}", "Residual per lane:"]
    for lane in lanes:
        res, day = counts.get(f"{lane.name} residual"), counts.get(f"{lane.name} 24h")
        if res is None:
            missing.append(f"{lane.name} residual")
        else:
            out.append(f"  {lane.name}: {res:,}")
        if day is None:
            missing.append(f"{lane.name} 24h")
        elif day == 0:
            broken.append(lane.name)
        for key, i, _, _ in lane.noise:
            if key not in counts:
                missing.append(key)
                continue
            line, n = lane.lines[i], counts[key]
            base = baselines(line, lane.logs)
            if base is None:
                unreadable.append(f"  {lane.name}: {signature(line)}")
            elif app not in base:
                unset.append(f"  {lane.name}: {signature(line)}: {n:,}")
                lane.lines[i] = with_baseline(line, app, n)
            elif grown(base[app], n):
                grew.append(f"  {lane.name}: {signature(line)} | {app} {base[app]:,} -> {n:,}")
        if write:
            lane.write()
    out += ["No line in the last 24h, so the lane filter may be broken:"] + [f"  {b}" for b in broken or ["none"]]
    out += [f"Grown Noise (at least {GROWTH}x its baseline and {FLOOR} or more):"] + (grew or ["  none"])
    note = "written" if write else "not written, pass --write"
    out += [f"No baseline for {app}, so this census's count becomes it ({note}):"] + (unset or ["  none"])
    if unreadable:
        out += ["Unreadable 7d field (left as is; rewrite it as references/formats.md shows):"] + unreadable
    if missing:
        out.append("Missing from the output: " + ", ".join(missing))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["body", "read"])
    ap.add_argument("--app", required=True, help="the Logs App's name, as on the lanes' Logs lines")
    ap.add_argument("--af", default="_autofixer", type=pathlib.Path)
    ap.add_argument("--error-filter", help="body: the App's error filter from Sources.md")
    ap.add_argument("--end", help="body: the run's window end")
    ap.add_argument("--bare", type=int, default=BARE,
                    help=f"body: most bare terms per residual query (default {BARE}); lower it on too_many_nested_clauses")
    ap.add_argument("--output", type=pathlib.Path, help="read: the saved search_logs output")
    ap.add_argument("--write", action="store_true", help="read: write missing baselines into the lane files")
    a = ap.parse_args()
    if a.command == "body":
        if not (a.error_filter and a.end):
            ap.error("body needs --error-filter and --end")
        body = json.dumps(build_body(a.af, a.app, a.error_filter, a.end, a.bare), separators=(",", ":"))
        end = utc(a.end)
        print(body)
        print(f"search_logs on {a.app}: from {stamp(end - dt.timedelta(days=7))} to {stamp(end)}, {len(body):,} bytes",
              file=sys.stderr)
    else:
        if not a.output:
            ap.error("read needs --output")
        print(read(a.af, a.app, a.output.read_text(encoding="utf-8"), a.write))


if __name__ == "__main__":
    main()
