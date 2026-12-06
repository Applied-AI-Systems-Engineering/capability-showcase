"""Disconnected scope-review and repair example. Standard library only."""
from copy import deepcopy
import hashlib
import json
import re


class Conflict(ValueError):
    """An event was reused differently or a new event has a stale revision."""


class Rejected(ValueError):
    """Input does not match the bounded demonstration contract."""


CASES = (("  city garden  ", "City Garden"),
         ("  train station  ", "Train Station"))
FORMATTERS = {"strip": str.strip, "title": lambda text: text.strip().title()}


def digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class Workflow:
    """In-memory guards, not authorization for an external system."""

    def __init__(self):
        self._receipts = []
        self._events = {}

    @property
    def revision(self):
        return len(self._receipts)

    @property
    def receipts(self):
        return deepcopy(self._receipts)

    def attempt(self, event_id, expected_revision, proposal, *, approved):
        if not isinstance(event_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", event_id):
            raise Rejected("event_id must be a bounded identifier")
        if type(expected_revision) is not int or expected_revision < 0:
            raise Rejected("expected_revision must be a nonnegative integer")
        if type(approved) is not bool:
            raise Rejected("approved must be a boolean fixture value")
        if not isinstance(proposal, dict) or set(proposal) != {"path", "mode"}:
            raise Rejected("proposal must contain exactly path and mode")
        path, mode = proposal["path"], proposal["mode"]
        if not isinstance(path, str) or not 1 <= len(path) <= 160:
            raise Rejected("path must be a bounded string")
        if not isinstance(mode, str) or mode not in FORMATTERS:
            raise Rejected("mode must name a built-in formatter fixture")
        fingerprint = digest({"proposal": proposal, "approved": approved})
        if event_id in self._events:
            previous_fingerprint, previous = self._events[event_id]
            if fingerprint != previous_fingerprint:
                raise Conflict("event_id already used for different input")
            return deepcopy(previous)
        if expected_revision != self.revision:
            raise Conflict("stale revision; read current receipts before retrying")

        checks = []
        if path != "formatter.py":
            status = "outside-scope"
        elif not approved:
            status = "awaiting-approval"
        else:
            formatter = FORMATTERS[mode]
            for text, expected in CASES:
                actual = formatter(text)
                checks.append({"input": text, "expected": expected, "actual": actual,
                               "passed": actual == expected})
            status = "verified" if all(item["passed"] for item in checks) else "needs-repair"
        receipt = {"event_id": event_id, "revision": self.revision + 1,
                   "proposal": deepcopy(proposal), "approval_fixture": approved,
                   "status": status, "checks": checks,
                   "verified_digest": digest(checks) if status == "verified" else None}
        self._receipts.append(deepcopy(receipt))
        self._events[event_id] = (fingerprint, deepcopy(receipt))
        return deepcopy(receipt)


def run_example():
    flow = Workflow()
    steps = (("outside", "private.py", "strip", True),
             ("review", "formatter.py", "strip", False),
             ("first-check", "formatter.py", "strip", True),
             ("repair", "formatter.py", "title", True))
    for event, path, mode, approved in steps:
        flow.attempt(event, flow.revision, {"path": path, "mode": mode}, approved=approved)
    return flow.receipts


if __name__ == "__main__":
    print(json.dumps(run_example(), indent=2))
