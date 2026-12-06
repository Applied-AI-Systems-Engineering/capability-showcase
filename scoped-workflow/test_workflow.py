"""Behavioral tests for the disconnected scope and repair example."""
import copy
import unittest
from workflow import Workflow, Conflict, Rejected, run_example


class WorkflowTests(unittest.TestCase):
    def proposal(self, mode="strip", path="formatter.py"):
        return {"path": path, "mode": mode}

    def test_unapproved_proposal_does_not_execute(self):
        flow = Workflow()
        receipt = flow.attempt("try-1", 0, self.proposal(), approved=False)
        self.assertEqual(receipt["status"], "awaiting-approval")
        self.assertEqual(receipt["checks"], [])
        self.assertEqual(flow.revision, 1)

    def test_outside_scope_does_not_execute(self):
        for path in ("../formatter.py", "/formatter.py", "private.py", "C:/formatter.py"):
            with self.subTest(path=path):
                result = Workflow().attempt("try-1", 0, self.proposal(path=path), approved=True)
                self.assertEqual(result["status"], "outside-scope")
                self.assertEqual(result["checks"], [])

    def test_failed_check_is_not_success(self):
        result = Workflow().attempt("try-1", 0, self.proposal(), approved=True)
        self.assertEqual(result["status"], "needs-repair")
        self.assertTrue(any(not check["passed"] for check in result["checks"]))
        self.assertIsNone(result["verified_digest"])

    def test_repair_preserves_failed_attempt(self):
        flow = Workflow()
        first = flow.attempt("try-1", 0, self.proposal(), approved=True)
        second = flow.attempt("try-2", 1, self.proposal("title"), approved=True)
        self.assertEqual(first["status"], "needs-repair")
        self.assertEqual(second["status"], "verified")
        self.assertTrue(all(item["passed"] for item in second["checks"]))
        self.assertEqual(len(flow.receipts), 2)
        self.assertEqual(len(second["verified_digest"]), 64)

    def test_same_event_replay_has_no_effect_even_with_old_revision(self):
        flow = Workflow()
        original = flow.attempt("try-1", 0, self.proposal("title"), approved=True)
        replay = flow.attempt("try-1", 0, self.proposal("title"), approved=True)
        self.assertEqual(original, replay)
        self.assertEqual(flow.revision, 1)
        self.assertEqual(len(flow.receipts), 1)

    def test_changed_event_replay_is_rejected(self):
        flow = Workflow()
        flow.attempt("try-1", 0, self.proposal(), approved=True)
        with self.assertRaises(Conflict):
            flow.attempt("try-1", 1, self.proposal("title"), approved=True)
        self.assertEqual(flow.revision, 1)

    def test_stale_new_event_cannot_overwrite_state(self):
        flow = Workflow()
        flow.attempt("try-1", 0, self.proposal(), approved=False)
        with self.assertRaises(Conflict):
            flow.attempt("try-2", 0, self.proposal("title"), approved=True)
        self.assertEqual(len(flow.receipts), 1)

    def test_unknown_formatter_is_data_never_executable(self):
        flow = Workflow()
        with self.assertRaises(Rejected):
            flow.attempt("try-1", 0, self.proposal("__import__('os')"), approved=True)
        self.assertEqual(flow.revision, 0)

    def test_input_types_are_strict(self):
        for event, rev, proposal, approved in (
            ("", 0, self.proposal(), True),
            ("try", True, self.proposal(), True),
            ("try", 0, [], True),
            ("try", 0, self.proposal(), "yes"),
            ("try", 0, {**self.proposal(), "extra": "no"}, True),
        ):
            with self.subTest(event=event, rev=rev, proposal=proposal, approved=approved):
                with self.assertRaises(Rejected):
                    Workflow().attempt(event, rev, proposal, approved=approved)

    def test_readbacks_cannot_mutate_stored_evidence(self):
        flow = Workflow()
        proposal = self.proposal("title")
        result = flow.attempt("try-1", 0, proposal, approved=True)
        snapshot = copy.deepcopy(result)
        proposal["mode"] = "strip"
        result["checks"].clear()
        all_receipts = flow.receipts
        all_receipts[0]["status"] = "forged"
        self.assertEqual(flow.receipts[0], snapshot)

    def test_replay_approval_change_is_a_conflict(self):
        flow = Workflow()
        flow.attempt("try-1", 0, self.proposal(), approved=False)
        with self.assertRaises(Conflict):
            flow.attempt("try-1", 1, self.proposal(), approved=True)

    def test_full_example_explains_each_outcome(self):
        results = run_example()
        self.assertEqual([r["status"] for r in results],
                         ["outside-scope", "awaiting-approval", "needs-repair", "verified"])
        self.assertEqual([r["revision"] for r in results], [1, 2, 3, 4])


if __name__ == "__main__":
    unittest.main()
