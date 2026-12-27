"""A test with a race in it: it passes most of the time. Try:
python3 skills/root-cause/scripts/repeat.py -n 40 -- python3 examples/flaky_test.py"""
import random
import sys
import threading
import time

results = {}


def fetch(name):
    time.sleep(random.uniform(0, 0.02))
    results[name] = "done"


worker = threading.Thread(target=fetch, args=("report",))
worker.start()
time.sleep(0.017)  # the bug: hoping the worker is finished instead of joining it
if results.get("report") != "done":
    sys.exit("AssertionError: report missing after 17 ms")
