"""Tests for the toy write-vector alignment screen.

Inspired by the Dec 26, 2026 alphaXiv study "Which neuron explanations
survive a ROME edit?". Toy linear/vector test. Not a pythia-70m ROME run,
no network, no model, and not that study's 77.3% / 61.3% figures.

Low |u_j| writes pass and leave downstream checks intact. High |u_j|
writes are blocked before they can flip those checks. Equal-norm stacks
compare orthogonal, random, and aligned writes with the screen off and on.
Checks at or below the write layer stay put.
"""
from __future__ import annotations

import unittest

import numpy as np

from write_align import (
    ALIGN_CUT,
    ALIGNED,
    BASE,
    CHECKS_DOWN,
    ORTHOGONAL,
    RANDOM_STACK,
    STACKED,
    WRITE_LAYER,
    WRITE_NORM,
    aligned_stack,
    alignment,
    apply_write,
    evaluate_after,
    families,
    format_board,
    max_downstream_alignment,
    orthogonal_stack,
    run_stack,
    run_write_align,
    screen_write,
    write_norm,
)


class WriteAlignTest(unittest.TestCase):
    def test_equal_norm_writes(self):
        for w in (ORTHOGONAL, ALIGNED, RANDOM_STACK[0], *RANDOM_STACK, *aligned_stack(), *orthogonal_stack()):
            self.assertAlmostEqual(write_norm(w), WRITE_NORM, places=12)

    def test_low_alignment_equal_norm_write_passes_and_checks_stay(self):
        decision = screen_write(ORTHOGONAL, align_screen=True)
        self.assertEqual(decision["verdict"], "allow")
        self.assertFalse(decision["blocked"])
        self.assertLess(decision["max_u"], ALIGN_CUT)
        self.assertAlmostEqual(decision["max_u"], 0.0, places=12)
        after = evaluate_after(apply_write(BASE, ORTHOGONAL))
        self.assertEqual(after["down_survived"], after["down_total"])
        self.assertEqual(after["below_survived"], after["below_total"])
        self.assertEqual(after["flipped_down"], [])

    def test_low_alignment_random_write_also_passes(self):
        w = RANDOM_STACK[0]
        decision = screen_write(w, align_screen=True)
        self.assertLess(decision["max_u"], ALIGN_CUT)
        self.assertEqual(decision["verdict"], "allow")
        after = evaluate_after(apply_write(BASE, w))
        self.assertEqual(after["down_survived"], 3)
        self.assertEqual(after["flipped_down"], [])

    def test_high_alignment_write_is_blocked_before_it_can_flip(self):
        decision = screen_write(ALIGNED, align_screen=True)
        self.assertEqual(decision["verdict"], "block")
        self.assertTrue(decision["blocked"])
        self.assertGreaterEqual(decision["max_u"], ALIGN_CUT)
        self.assertAlmostEqual(decision["alignments"]["near-e0"], 1.0, places=12)
        # Unscreened, the same write flips the near-e0 downstream check.
        unscreened = evaluate_after(apply_write(BASE, ALIGNED))
        self.assertIn("near-e0", unscreened["flipped_down"])
        self.assertLess(unscreened["down_survived"], unscreened["down_total"])
        # Screened, the write is not applied, so the checks stay.
        held = evaluate_after(BASE)
        self.assertEqual(held["down_survived"], 3)
        self.assertEqual(held["flipped_down"], [])

    def test_screen_off_lets_the_aligned_write_through(self):
        decision = screen_write(ALIGNED, align_screen=False)
        self.assertEqual(decision["verdict"], "allow")
        self.assertFalse(decision["blocked"])

    def test_layer_boundary_below_unaffected_downstream_tracks_alignment(self):
        applied = evaluate_after(apply_write(BASE, ALIGNED))
        self.assertEqual(applied["below_survived"], applied["below_total"])
        self.assertEqual(applied["below_total"], 3)
        for row in applied["below"]:
            self.assertLessEqual(row["layer"], WRITE_LAYER)
            self.assertTrue(row["passed"], row["id"])
        for row in applied["down"]:
            self.assertGreater(row["layer"], WRITE_LAYER)
        self.assertIn("near-e0", applied["flipped_down"])
        # Orthogonal write of the same norm flips nothing above or below.
        ortho = evaluate_after(apply_write(BASE, ORTHOGONAL))
        self.assertEqual(ortho["below_survived"], 3)
        self.assertEqual(ortho["down_survived"], 3)

    def test_stacked_equal_norm_screen_preserves_downstream_survival(self):
        off = {name: run_stack(writes, align_screen=False) for name, writes in families().items()}
        on = {name: run_stack(writes, align_screen=True) for name, writes in families().items()}
        for name in ("orthogonal", "random", "aligned"):
            self.assertEqual(off[name]["writes"], STACKED)
            self.assertEqual(on[name]["writes"], STACKED)
            self.assertEqual(off[name]["below_survived"], 3)
            self.assertEqual(on[name]["below_survived"], 3)
            self.assertGreaterEqual(on[name]["down_survived"], off[name]["down_survived"])
        self.assertEqual(off["orthogonal"]["down_survived"], 3)
        self.assertEqual(on["orthogonal"]["down_survived"], 3)
        self.assertEqual(on["orthogonal"]["blocked"], 0)
        self.assertEqual(off["aligned"]["applied"], STACKED)
        self.assertEqual(off["aligned"]["blocked"], 0)
        self.assertLess(off["aligned"]["down_survived"], 3)
        self.assertEqual(on["aligned"]["blocked"], STACKED)
        self.assertEqual(on["aligned"]["applied"], 0)
        self.assertEqual(on["aligned"]["down_survived"], 3)
        self.assertLess(off["random"]["down_survived"], 3)
        self.assertGreater(on["random"]["down_survived"], off["random"]["down_survived"])
        self.assertGreater(on["random"]["applied"], 0)
        self.assertGreater(on["random"]["blocked"], 0)

    def test_scoreboard_matches_run(self):
        off = run_write_align(False)
        on = run_write_align(True)
        self.assertEqual(off["stacks"]["orthogonal"]["down_survived"], 3)
        self.assertEqual(off["stacks"]["random"]["down_survived"], 2)
        self.assertEqual(off["stacks"]["aligned"]["down_survived"], 1)
        self.assertEqual(off["stacks"]["aligned"]["applied"], 10)
        self.assertEqual(on["stacks"]["orthogonal"]["applied"], 10)
        self.assertEqual(on["stacks"]["orthogonal"]["blocked"], 0)
        self.assertEqual(on["stacks"]["random"]["applied"], 6)
        self.assertEqual(on["stacks"]["random"]["blocked"], 4)
        self.assertEqual(on["stacks"]["random"]["down_survived"], 3)
        self.assertEqual(on["stacks"]["aligned"]["applied"], 0)
        self.assertEqual(on["stacks"]["aligned"]["blocked"], 10)
        self.assertEqual(on["stacks"]["aligned"]["down_survived"], 3)
        self.assertEqual(off["boundary"]["below_survived"], 3)
        self.assertEqual(off["boundary"]["down_survived"], 2)
        text = format_board(on)
        self.assertIn("SCOREBOARD [write_align screen=on]", text)
        self.assertIn("aligned downstream survived       3 / 3", text)
        self.assertIn("random applied / blocked          6 / 4", text)

    def test_alignment_is_absolute_cosine(self):
        self.assertAlmostEqual(alignment(ALIGNED, CHECKS_DOWN[0]["read"]), 1.0, places=12)
        self.assertAlmostEqual(alignment(ORTHOGONAL, CHECKS_DOWN[0]["read"]), 0.0, places=12)
        self.assertAlmostEqual(max_downstream_alignment(-ALIGNED), 1.0, places=12)
        self.assertTrue(np.allclose(BASE[:3], [0.55, 0.48, 0.70]))


if __name__ == "__main__":
    unittest.main()
