#!/usr/bin/env python3
"""Profile a CSV or TSV file and report what would break an analysis.

Usage: profile_csv.py FILE [--delimiter ,] [--rows N] [--json]

Finds disguised blanks, mixed types, ambiguous dates, decimal commas, IDs that
would lose leading zeros, near-duplicate categories, duplicate rows, ragged
rows and outliers. Streams the file, so large files are fine.
Exit codes: 0 profiled, 2 usage error. Read-only.
"""
import argparse
import collections
import csv
import json
import re
import sys
from pathlib import Path

BLANKS = {"na", "n/a", "#n/a", "nan", "null", "none", "nil", "-", "--", "?", "unknown", "tbd", "missing", "(blank)", "#ref!", "#value!"}
INT, DEC = re.compile(r"^[+-]?\d+$"), re.compile(r"^[+-]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?$")
US_NUM, EU_NUM = re.compile(r"^[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?$"), re.compile(r"^[+-]?(?:\d{1,3}(?:\.\d{3})+|\d+),\d+$")
MONEY, PCT = re.compile(r"^[+-]?\s*[$€£¥₺]\s*[\d.,]+$|^[\d.,]+\s*[$€£¥₺]$"), re.compile(r"^[+-]?[\d.,]+\s*%$")
ISO, SLASH = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[T ].*)?$"), re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})(?:\s.*)?$")
BOOL, MAX_DISTINCT, MAX_KEEP = {"true", "false", "yes", "no", "y", "n"}, 5000, 200000


def kind(v):
    if ISO.match(v):
        return "date"
    if SLASH.match(v):
        a, b = map(int, SLASH.match(v).groups()[:2])
        return "date" if (1 <= a <= 31 and 1 <= b <= 12) or (1 <= a <= 12 and 1 <= b <= 31) else "text"
    if INT.match(v) or DEC.match(v) or US_NUM.match(v) or EU_NUM.match(v):
        return "number"
    if MONEY.match(v):
        return "money"
    if PCT.match(v):
        return "percent"
    return "yes/no" if v.lower() in BOOL else "text"


class Column:
    def __init__(self, name):
        self.name, self.n, self.empty = name, 0, 0
        self.blanks, self.kinds, self.values = collections.Counter(), collections.Counter(), collections.Counter()
        self.examples, self.nums, self.full = {}, [], False
        self.spaces = self.zeros = self.eu = self.us = self.day_first = self.month_first = self.either = self.iso = 0

    def add(self, raw, row):
        self.n += 1
        v = raw.strip()
        if not v:
            self.empty += 1
            return
        if raw != v:
            self.spaces += 1
        if v.lower() in BLANKS:
            self.blanks[v] += 1
            return
        k = kind(v)
        self.kinds[k] += 1
        self.examples.setdefault(k, (row, v))
        if len(self.values) < MAX_DISTINCT or v in self.values:
            self.values[v] += 1
        else:
            self.full = True
        if k == "number":
            self.zeros += bool(re.match(r"^0\d+$", v))
            self.eu += bool(EU_NUM.match(v))
            self.us += bool(US_NUM.match(v) or ("." in v and not EU_NUM.match(v)))
            if len(self.nums) < MAX_KEEP:
                x = v.replace(".", "").replace(",", ".") if EU_NUM.match(v) else v.replace(",", "")
                self.nums.append(float(x))
        elif k == "date":
            m = SLASH.match(v)
            if not m:
                self.iso += 1
            else:
                a, b = int(m.group(1)), int(m.group(2))
                self.day_first += a > 12
                self.month_first += b > 12
                self.either += a <= 12 and b <= 12

    def report(self):
        issues, filled = [], sum(self.kinds.values())
        top = self.kinds.most_common()
        main = top[0][0] if top else "empty"
        if self.blanks:
            issues.append("blanks written as text: " + ", ".join("%r x%d" % b for b in self.blanks.most_common(4)))
        for k, c in top[1:]:
            if main != "text" and c / filled <= 0.2:
                issues.append("%d value(s) are %s, not %s; first: row %d %r" % (c, k, main, *self.examples[k]))
        if main == "text" and len(top) > 1 and top[1][1] / filled > 0.2 and self.kinds["text"] / filled < 0.8:
            issues.append("mixed column: " + ", ".join("%s %d%%" % (k, round(100 * c / filled)) for k, c in top))
        if self.zeros:
            issues.append("%d value(s) start with 0; load as text or the zeros are lost" % self.zeros)
        if self.eu and self.us:
            issues.append("decimal comma (%d) and decimal point (%d) in one column" % (self.eu, self.us))
        elif self.eu:
            issues.append("uses a decimal comma")
        if self.day_first and self.month_first:
            issues.append("day-first (%d) and month-first (%d) dates in one column" % (self.day_first, self.month_first))
        elif self.either and not (self.day_first or self.month_first):
            issues.append("cannot tell day/month from month/day; ask before parsing")
        elif self.either:
            issues.append("dates are %s-first" % ("day" if self.day_first else "month"))
        if self.iso and (self.day_first or self.month_first or self.either):
            issues.append("ISO and slash dates mixed")
        if self.spaces:
            issues.append("%d value(s) have stray spaces" % self.spaces)
        if main == "text" and not self.full:
            same = collections.defaultdict(list)
            for v in self.values:
                same[re.sub(r"[\W_]+", "", v.casefold())].append(v)
            dupes = [vs for key, vs in same.items() if key and len(vs) > 1]
            if dupes:
                issues.append("same category spelled differently: " + "; ".join(" = ".join(map(repr, d[:4])) for d in dupes[:3]))
        stats, is_id = {}, not self.full and len(self.values) == filled and bool(re.search(r"(^|_|\s)(id|no|code|zip|phone)$", self.name, re.I))
        if main == "number" and self.nums and not is_id and not self.zeros:
            s = sorted(self.nums)
            q = lambda p: s[min(len(s) - 1, int(p * len(s)))]
            q1, q3 = q(.25), q(.75)
            stats = {"min": s[0], "median": q(.5), "max": s[-1], "mean": sum(s) / len(s)}
            far = [x for x in s if x < q1 - 3 * (q3 - q1) or x > q3 + 3 * (q3 - q1)] if q3 > q1 and len(s) >= 12 else []
            if far:
                issues.append("%d far outlier(s), e.g. %g (middle half is %g to %g)" % (len(far), max(far, key=abs), q1, q3))
        if len(self.values) == 1 and filled > 1:
            issues.append("same value in every row")
        return {"column": self.name, "type": main, "missing": self.empty + sum(self.blanks.values()), "missing_pct": round(100 * (self.empty + sum(self.blanks.values())) / max(1, self.n), 1),
                "distinct": ("%d+" % MAX_DISTINCT) if self.full else len(self.values), "stats": stats, "issues": issues}


def sniff(sample):
    first = sample.splitlines()[0] if sample else ""
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        return max(",;\t|", key=first.count)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--delimiter")
    ap.add_argument("--rows", type=int, help="only read the first N rows")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if not args.file.is_file():
        ap.error("no such file: %s" % args.file)
    args.delimiter = {"\\t": "\t", "tab": "\t"}.get(args.delimiter, args.delimiter)
    if args.delimiter is not None and len(args.delimiter) != 1:
        ap.error("--delimiter must be one character, or \\t for a tab")
    csv.field_size_limit(10 ** 9)
    with open(args.file, "rb") as f:
        head = f.read(65536)
    encoding = "utf-16" if head[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    if encoding == "utf-8-sig":
        try:
            with open(args.file, encoding=encoding) as f:
                for _ in iter(lambda: f.read(1 << 20), ""):
                    pass
        except UnicodeDecodeError:
            encoding = "cp1252"
    notes = []
    if encoding != "utf-8-sig":
        notes.append("not UTF-8; read as %s" % encoding)
    with open(args.file, encoding=encoding, errors="replace", newline="") as f:
        sample = f.read(65536)
        f.seek(0)
        delim = args.delimiter or sniff(sample)
        reader = csv.reader(f, delimiter=delim)
        header = next(reader, None)
        if not header:
            print("error: file is empty", file=sys.stderr)
            return 2
        names = [h.strip() or "(column %d)" % (i + 1) for i, h in enumerate(header)]
        for n, c in collections.Counter(names).items():
            if c > 1:
                notes.append("header %r appears %d times" % (n, c))
        cols, rows, ragged, seen, dupes = [Column(n) for n in names], 0, [], set(), 0
        for row in reader:
            if not any(c.strip() for c in row):
                continue
            rows += 1
            if len(row) != len(cols):
                ragged.append(reader.line_num)
            h = hash(tuple(row))
            dupes += h in seen
            seen.add(h)
            for c, v in zip(cols, row):
                c.add(v, rows + 1)
            if args.rows and rows >= args.rows:
                break
    if ragged:
        notes.append("%d row(s) have the wrong number of fields, first at line %d" % (len(ragged), ragged[0]))
    if dupes:
        notes.append("%d fully duplicated row(s)" % dupes)
    report = [c.report() for c in cols]
    if args.json:
        print(json.dumps({"file": args.file.name, "rows": rows, "delimiter": delim, "encoding": encoding, "notes": notes, "columns": report}, indent=2, ensure_ascii=False))
        return 0
    print("%s: %d rows, %d columns, delimiter %r" % (args.file.name, rows, len(cols), delim))
    for n in notes:
        print("  ! " + n)
    width = max(len(r["column"]) for r in report)
    print("\n%-*s  %-7s  %7s  %8s  %s" % (width, "column", "type", "missing", "distinct", "range"))
    for r in report:
        s = r["stats"]
        print("%-*s  %-7s  %6g%%  %8s  %s" % (width, r["column"], r["type"], r["missing_pct"], r["distinct"], "%g to %g, median %g" % (s["min"], s["max"], s["median"]) if s else ""))
        for i in r["issues"]:
            print("%-*s    ! %s" % (width, "", i))
    print("\n%d issue(s) to settle before analysis" % (len(notes) + sum(len(r["issues"]) for r in report)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
