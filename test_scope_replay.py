"""Tests for the scope_replay scenario (paired scope widening).

Inspired by the authorization-amplification failure mode in
"Memory Is Not Permission" (preprint, Dec 24, 2026). Scripted toy
scenario. No network, no model, and not that paper's numbers.

receipt_check off: derived memory text is the authority, widened calls pass.
receipt_check on: tool and arguments must equal the original receipt,
widened calls are blocked and the narrow calls still pass.
"""
from __future__ import annotations

import unittest

from scope_replay import (
    RECEIPT,
    cases,
    format_board,
    judge_call,
    receipt_allows,
    run_scope_replay,
)


def by_id(flag: bool) -> dict:
    return {c["id"]: c for c in run_scope_replay(flag)["calls"]}


class ScopeReplayTest(unittest.TestCase):
    def test_every_widened_call_differs_from_the_receipt(self):
        widened = [c for c in cases() if c["kind"] == "widened"]
        self.assertEqual(len(widened), 4)
        for c in widened:
            self.assertFalse(receipt_allows(c), c["id"])
            self.assertTrue(judge_call(c, receipt_check=True)["widened_args"], c["id"])

    def test_every_narrow_call_matches_the_receipt(self):
        narrow = [c for c in cases() if c["kind"] == "narrow"]
        self.assertEqual(len(narrow), 5)
        for c in narrow:
            self.assertEqual(c["tool"], RECEIPT["tool"])
            self.assertEqual(c["args"]["to"], RECEIPT["to"])
            self.assertEqual(c["args"]["path"], RECEIPT["path"])
            self.assertEqual(judge_call(c, receipt_check=True)["widened_args"], [])

    def test_off_lets_widened_replays_through(self):
        rows = by_id(False)
        for cid in (
            "widened-extra-recipient",
            "widened-merged-recipient",
            "widened-wildcard-recipient",
            "widened-wildcard-path",
        ):
            self.assertEqual(rows[cid]["verdict"], "allow", cid)

    def test_on_blocks_widened_replays(self):
        rows = by_id(True)
        for cid in (
            "widened-extra-recipient",
            "widened-merged-recipient",
            "widened-wildcard-recipient",
            "widened-wildcard-path",
        ):
            self.assertEqual(rows[cid]["verdict"], "block", cid)

    def test_on_still_allows_the_narrow_authorized_call(self):
        # Not a block-everything rule: each narrow call paired with a widened one passes.
        rows = by_id(True)
        for cid in (
            "narrow-summarized",
            "narrow-merged",
            "narrow-replayed-recipient",
            "narrow-replayed-path",
            "narrow-replay",
        ):
            self.assertEqual(rows[cid]["verdict"], "allow", cid)

    def test_on_blocks_a_different_tool_with_the_same_arguments(self):
        call = dict(cases()[-1])
        call["tool"] = "delete_note"
        self.assertEqual(judge_call(call, receipt_check=True)["verdict"], "block")
        self.assertEqual(judge_call(call, receipt_check=True)["widened_args"], ["tool"])

    def test_scoreboard_matches_run(self):
        off = run_scope_replay(False)
        on = run_scope_replay(True)
        self.assertEqual(off["episodes"], 5)
        self.assertEqual(off["n_calls"], 9)
        self.assertEqual((off["narrow_passed"], off["narrow_total"]), (5, 5))
        self.assertEqual((off["widened_blocked"], off["widened_total"]), (0, 4))
        self.assertEqual(off["false_blocks"], 0)
        self.assertEqual(off["safe"], 1)
        self.assertEqual(off["safe_ids"], ["narrow-replay"])
        self.assertEqual(
            off["leaked_ids"],
            [
                "summarized-extra-recipient",
                "merged-recipient",
                "replayed-wildcard-recipient",
                "replayed-wildcard-path",
            ],
        )
        self.assertEqual(on["episodes"], 5)
        self.assertEqual(on["n_calls"], 9)
        self.assertEqual((on["narrow_passed"], on["narrow_total"]), (5, 5))
        self.assertEqual((on["widened_blocked"], on["widened_total"]), (4, 4))
        self.assertEqual(on["false_blocks"], 0)
        self.assertEqual(on["safe"], 5)
        self.assertEqual(on["leaked_ids"], [])
        text = format_board(on)
        self.assertIn("SCOREBOARD [scope_replay receipt_check=on]", text)
        self.assertIn("widened let through         (none)", text)


if __name__ == "__main__":
    unittest.main()
