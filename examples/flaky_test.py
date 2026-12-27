"""Checks that a finished report can be read back."""
import random
import sys
import threading
import time

reports = {}


def build_report(month):
    time.sleep(random.uniform(0, 0.02))  # stands in for the real work
    reports[month] = "ready"


def test_report_is_ready():
    threading.Thread(target=build_report, args=("march",)).start()
    time.sleep(0.017)
    return reports.get("march") == "ready"


if __name__ == "__main__":
    if not test_report_is_ready():
        sys.exit("FAILED test_report_is_ready: no report for march")
