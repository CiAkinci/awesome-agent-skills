#!/usr/bin/env python3
"""Run a command many times, group the failures, and say what the numbers prove.

Usage: repeat.py [-n 20] [--timeout SEC] [--until-fail] [--baseline RATE] -- COMMAND [ARGS ...]

Reports the failure rate, one sample per distinct failure, and how many clean
runs you need before "it is fixed" is a fair claim. After a fix, pass the old
rate with --baseline 0.15 to have the result judged against it.

Exit codes: 0 every run passed, 1 some run failed, 2 usage error.
It runs exactly the command you give it and nothing else.
"""
import argparse
import collections
import json
import math
import os
import re
import signal
import subprocess
import sys
import time


def signature(output):
    """Collapse the parts of an error that change between runs."""
    lines = [l.strip() for l in output.splitlines() if l.strip()]
    keep = [l for l in lines if re.search(r"error|exception|fail|panic|assert|timed? ?out|expected|refused", l, re.I)] or lines[-3:]
    text = " | ".join(keep[:3])
    text = re.sub(r"0x[0-9a-fA-F]+|\b[0-9a-f]{8,}\b", "<hex>", text)
    return re.sub(r"\d+(?:\.\d+)?", "<n>", text)[:300] or "(no output)"


def runs_needed(rate, confidence=0.95):
    """Clean runs in a row needed before a bug of this rate would have shown itself."""
    if rate >= 1:
        return 1
    return math.ceil(math.log(1 - confidence) / math.log(1 - rate))


def run_once(cmd, timeout):
    """(exit code, output) of one run. After a timeout its child processes are stopped too, or they would pile up."""
    group = hasattr(os, "killpg")
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=group)
    try:
        out, late = p.communicate(timeout=timeout)[0], False
    except BaseException as e:
        try:
            os.killpg(p.pid, signal.SIGKILL) if group else p.kill()
        except OSError:
            pass  # it ended in the meantime
        if not isinstance(e, subprocess.TimeoutExpired):
            raise
        p.wait()
        out, late = e.stdout or b"", True
    return ("timeout", out.decode("utf-8", "replace") + "\ntimed out") if late else (p.returncode, out.decode("utf-8", "replace"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-n", "--runs", type=int, default=20)
    ap.add_argument("--timeout", type=float, default=300, help="seconds per run (default 300)")
    ap.add_argument("--until-fail", action="store_true", help="stop at the first failure")
    ap.add_argument("--baseline", type=float, help="failure rate before the fix, between 0 and 1")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("command", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    cmd = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not cmd or args.runs < 1:
        ap.error("give a command after --")
    if args.baseline is not None and not 0 < args.baseline <= 1:
        ap.error("--baseline must be above 0 and at most 1")
    groups, samples, times, done = collections.Counter(), {}, [], 0
    for i in range(args.runs):
        start = time.time()
        try:
            code, out = run_once(cmd, args.timeout)
        except OSError as e:
            print("cannot run %s: %s" % (cmd[0], e), file=sys.stderr)
            return 2
        times.append(time.time() - start)
        done += 1
        if code != 0:
            key = "exit %s: %s" % (code, signature(out))
            groups[key] += 1
            samples.setdefault(key, (i + 1, out.strip().splitlines()[-12:]))
        if not args.json and sys.stderr.isatty():
            print("\r%d/%d runs, %d failed" % (done, args.runs, sum(groups.values())), end="", file=sys.stderr)
        if code != 0 and args.until_fail:
            break
    if not args.json and sys.stderr.isatty():
        print("\r" + " " * 40 + "\r", end="", file=sys.stderr)
    failed = sum(groups.values())
    rate = failed / done
    if failed and args.until_fail:
        verdict = "Stopped at the first failure (run %d). Run again without --until-fail to measure the rate." % done
    elif failed == done:
        verdict = "Fails every time. This is deterministic: debug it directly, no more repeats needed."
    elif failed:
        verdict = "Flaky. After a fix, %d clean runs in a row give 95%% confidence it is gone." % runs_needed(rate)
    elif args.baseline:
        need = runs_needed(args.baseline)
        verdict = ("%d clean runs beat the %d needed at a %g%% failure rate: 95%% confidence it is fixed." % (done, need, args.baseline * 100)
                   if done >= need else "Not proven yet: %d clean runs, but a %g%% failure rate needs %d." % (done, args.baseline * 100, need))
    else:
        verdict = "No failures. A bug that hits up to %.0f%% of runs could still hide in a sample this small." % (100 * (1 - 0.05 ** (1 / done)))
    if args.json:
        print(json.dumps({"runs": done, "failed": failed, "rate": rate, "verdict": verdict,
                          "failures": [{"count": c, "signature": k, "first_run": samples[k][0], "tail": samples[k][1]} for k, c in groups.most_common()]}, indent=2))
    else:
        times.sort()
        print("%d runs: %d passed, %d failed (%.0f%%)" % (done, done - failed, failed, rate * 100))
        print("time: median %.2fs, slowest %.2fs" % (times[len(times) // 2], times[-1]))
        for n, (key, count) in enumerate(groups.most_common(), 1):
            first, tail = samples[key]
            print("\nfailure %d of %d, seen %dx, first on run %d" % (n, len(groups), count, first))
            for l in tail:
                print("  " + l)
        print("\n" + verdict)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
