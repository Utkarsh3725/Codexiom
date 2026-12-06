"""Pytest plugin preserving real node IDs, including parameter IDs and phases."""
import json
import os
from pathlib import Path

items = {}
collection_errors = []


def pytest_collection_finish(session):
    for item in session.items:
        items[item.nodeid] = {}


def pytest_collectreport(report):
    if report.failed:
        collection_errors.append(report.nodeid)


def pytest_runtest_logreport(report):
    outcome = report.outcome
    if hasattr(report, "wasxfail"):
        outcome = "xfail" if report.skipped else "xpass"
    items.setdefault(report.nodeid, {})[report.when] = outcome


def pytest_sessionfinish(session, exitstatus):
    outcomes = {}
    for nodeid, phases in items.items():
        if "failed" in phases.values():
            outcomes[nodeid] = "fail" if phases.get("call") == "failed" and phases.get("setup") == phases.get("teardown") == "passed" else "error"
        elif "xpass" in phases.values():
            outcomes[nodeid] = "xpass"
        elif "xfail" in phases.values():
            outcomes[nodeid] = "xfail"
        elif "skipped" in phases.values():
            outcomes[nodeid] = "skip"
        elif all(phases.get(p) == "passed" for p in ("setup", "call", "teardown")):
            outcomes[nodeid] = "pass"
        else:
            outcomes[nodeid] = "incomplete"
    Path(os.environ["CODEXIOM_REPORT"]).write_text(json.dumps({
        "exit_code": int(exitstatus), "collection_errors": collection_errors,
        "outcomes": outcomes}, indent=2) + "\n")
