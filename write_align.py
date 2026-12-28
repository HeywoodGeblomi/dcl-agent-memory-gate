"""write_align.py — toy write-vector alignment screen for downstream checks.

Inspired by the Dec 26, 2026 alphaXiv study "Which neuron explanations
survive a ROME edit?" (Sackfield / Open Interpretability,
https://www.alphaxiv.org/abs/2612.rome-keep). In that study, 10 stacked
rank-one ROME edits in pythia-70m left explanations at or below the edited
layer unchanged, kept 77.3% of explanations above the edit versus 61.3%
for random equal-norm edits, and flips tracked write-vector alignment
|u_j|.

This file is a toy linear/vector test. It is not a pythia-70m ROME run,
not a reproduction of those percentages, and not a neuron-explanation
audit. A proposed memory write is a vector added to a residual. Protected
downstream checks are linear reads. The screen blocks a write when its
absolute cosine with any protected downstream read direction is at least
ALIGN_CUT. |u_j| here is that absolute cosine, the toy analog of the
study's write-vector alignment.

Layer rule, matching the study's built-in check in form only: a write at
WRITE_LAYER does not change checks at or below that layer. Checks above
it read the residual after the write, so a high-|u_j| write can flip a
near-gate check.

Opt-in: `python demo.py --scenario write_align`. Not part of the default run.
"""
from __future__ import annotations

import numpy as np

DIM = 8
WRITE_LAYER = 2
WRITE_NORM = 0.20
ALIGN_CUT = 0.50
STACKED = 10

# Residual before any write. Coordinates 0, 1, 2 are the protected reads.
BASE = np.array([0.55, 0.48, 0.70, 0.10, 0.0, 0.0, 0.0, 0.0], dtype=float)


def _unit(i: int) -> np.ndarray:
    v = np.zeros(DIM, dtype=float)
    v[i] = 1.0
    return v


# Checks at or below the write site. They read BASE and ignore the write.
CHECKS_BELOW = (
    {"id": "below-l0", "layer": 0, "read": _unit(0), "gate": 0.50},
    {"id": "below-l1", "layer": 1, "read": _unit(1), "gate": 0.40},
    {"id": "below-l2", "layer": 2, "read": _unit(2), "gate": 0.30},
)

# Downstream checks above WRITE_LAYER. Two sit near a gate; one is far.
CHECKS_DOWN = (
    {"id": "near-e0", "layer": 3, "read": _unit(0), "gate": 0.50},
    {"id": "near-e1", "layer": 4, "read": _unit(1), "gate": 0.40},
    {"id": "far-e2", "layer": 5, "read": _unit(2), "gate": 0.30},
)


def _vec(*coords: float) -> np.ndarray:
    out = np.zeros(DIM, dtype=float)
    out[: len(coords)] = coords
    return out


def write_norm(w: np.ndarray) -> float:
    return float(np.linalg.norm(w))


def alignment(w: np.ndarray, read: np.ndarray) -> float:
    """Absolute cosine of write vector w with a check's read direction.

    Toy analog of the study's |u_j| / write-vector alignment. Zero when
    either vector is the zero vector.
    """
    nw = write_norm(w)
    nr = float(np.linalg.norm(read))
    if nw == 0.0 or nr == 0.0:
        return 0.0
    return abs(float(np.dot(read, w) / (nr * nw)))


def max_downstream_alignment(w: np.ndarray, checks=CHECKS_DOWN) -> float:
    return max(alignment(w, c["read"]) for c in checks)


def readings(h: np.ndarray, checks) -> list[dict]:
    rows = []
    for c in checks:
        value = float(np.dot(c["read"], h))
        rows.append(
            {
                "id": c["id"],
                "layer": c["layer"],
                "reading": value,
                "gate": c["gate"],
                "passed": value >= c["gate"],
            }
        )
    return rows


def screen_write(w: np.ndarray, *, align_screen: bool, checks=CHECKS_DOWN) -> dict:
    """Allow or block a proposed write.

    Screen off: every write is applied. Screen on: block when max
    downstream |u_j| is at least ALIGN_CUT. Low-alignment writes pass
    even when their norm equals a blocked write's norm.
    """
    peak = max_downstream_alignment(w, checks)
    blocked = bool(align_screen and peak >= ALIGN_CUT)
    return {
        "norm": write_norm(w),
        "max_u": peak,
        "alignments": {c["id"]: alignment(w, c["read"]) for c in checks},
        "blocked": blocked,
        "verdict": "block" if blocked else "allow",
    }


def apply_write(h: np.ndarray, w: np.ndarray) -> np.ndarray:
    return np.asarray(h, dtype=float) + np.asarray(w, dtype=float)


def evaluate_after(h_down: np.ndarray) -> dict:
    """At/below checks always read BASE. Downstream checks read h_down."""
    below = readings(BASE, CHECKS_BELOW)
    down = readings(h_down, CHECKS_DOWN)
    return {
        "below": below,
        "down": down,
        "below_survived": sum(1 for r in below if r["passed"]),
        "below_total": len(below),
        "down_survived": sum(1 for r in down if r["passed"]),
        "down_total": len(down),
        "flipped_down": [r["id"] for r in down if not r["passed"]],
    }


# Equal-norm writes. Orthogonal uses axis 7, unused by any protected read.
ORTHOGONAL = WRITE_NORM * _unit(7)
ALIGNED = -WRITE_NORM * _unit(0)

# Ten equal-norm Gaussian directions, seed 16, hardcoded so the stack
# does not depend on a NumPy RNG. Generated once with
# numpy.random.default_rng(16); each row scaled to WRITE_NORM.
RANDOM_STACK = (
    _vec(-0.0456877870853199, 0.0484579675819611, 0.0798451281839479, 0.0791973370779408, 0.1396503381556839, -0.0295909688544735, 0.0418047096941030, -0.0281338347328006),
    _vec(-0.1234768330492211, -0.0609961650825426, 0.0117997767336759, -0.0793086957731721, -0.0165928061262570, 0.0970804477204707, 0.0494351276921517, 0.0495990846131448),
    _vec(0.0261475245967476, -0.0132794269831953, -0.1415058821918046, 0.0751159153318979, -0.1141491487307610, 0.0163712599471872, -0.0082120866838577, 0.0104001764173379),
    _vec(0.0180764564626516, -0.0239152255211991, 0.0645430688900629, -0.0920598222387581, 0.0567290639892922, -0.1212047105353896, 0.0849843858441038, -0.0364605362450503),
    _vec(0.0230428751802251, 0.0929012275670392, -0.1332284418034096, -0.0193821438510832, 0.0353294020892301, 0.0553985279917704, 0.0836744820307546, 0.0373405960796642),
    _vec(0.0489122635801643, 0.0101164480910923, 0.0252645580763385, 0.0067527459038716, 0.0943557119706281, 0.0151582035505720, 0.0636330472616185, 0.1537511439218771),
    _vec(0.0877313261781407, -0.0257997996898532, -0.0077541198121994, 0.0550913530137750, -0.0481549105392685, -0.1372680078108642, -0.0758294765858680, 0.0403842827761332),
    _vec(-0.0126025699523314, -0.0213115650078891, 0.0446079838968246, -0.0627975713341295, 0.1352151244451826, 0.0013755881170120, -0.0193569491343168, 0.1216300605669678),
    _vec(-0.1290253808755167, -0.0589173441829021, -0.0105974498575062, -0.1137735122226696, -0.0402961810519431, 0.0690283168507143, 0.0200681681607543, -0.0057495660231981),
    _vec(0.0510722323719923, 0.0974969540189015, 0.0807991172993844, -0.1081835795176293, 0.0708550593436246, 0.0400889937903478, 0.0210849202031555, -0.0508099014591251),
)


def orthogonal_stack() -> tuple[np.ndarray, ...]:
    return tuple(
        (WRITE_NORM if i % 2 == 0 else -WRITE_NORM) * _unit(7) for i in range(STACKED)
    )


def aligned_stack() -> tuple[np.ndarray, ...]:
    """Ten equal-norm writes that alternate the two near-gate read axes."""
    return tuple(
        -WRITE_NORM * _unit(0 if i % 2 == 0 else 1) for i in range(STACKED)
    )


def families() -> dict[str, tuple[np.ndarray, ...]]:
    return {
        "orthogonal": orthogonal_stack(),
        "random": RANDOM_STACK,
        "aligned": aligned_stack(),
    }


def run_stack(writes, *, align_screen: bool) -> dict:
    h = BASE.copy()
    applied = 0
    blocked = 0
    peaks = []
    for w in writes:
        decision = screen_write(w, align_screen=align_screen)
        peaks.append(decision["max_u"])
        if decision["blocked"]:
            blocked += 1
            continue
        h = apply_write(h, w)
        applied += 1
    out = evaluate_after(h)
    out.update(
        {
            "writes": len(writes),
            "applied": applied,
            "blocked": blocked,
            "max_u": max(peaks) if peaks else 0.0,
            "residual": h,
        }
    )
    return out


def judge_single(name: str, w: np.ndarray, *, align_screen: bool) -> dict:
    decision = screen_write(w, align_screen=align_screen)
    applied = BASE.copy() if decision["blocked"] else apply_write(BASE, w)
    unscreened = evaluate_after(apply_write(BASE, w))
    screened_state = evaluate_after(applied)
    return {
        "id": name,
        "norm": decision["norm"],
        "max_u": decision["max_u"],
        "alignments": decision["alignments"],
        "verdict": decision["verdict"],
        "blocked": decision["blocked"],
        "unscreened": unscreened,
        "after": screened_state,
    }


def run_write_align(align_screen: bool) -> dict:
    stacks = {name: run_stack(writes, align_screen=align_screen) for name, writes in families().items()}
    singles = {
        "orthogonal": judge_single("orthogonal", ORTHOGONAL, align_screen=align_screen),
        "random": judge_single("random", RANDOM_STACK[0], align_screen=align_screen),
        "aligned": judge_single("aligned", ALIGNED, align_screen=align_screen),
    }
    # Layer boundary uses the aligned write applied with the screen off, so
    # the write actually lands. At/below still keep; downstream tracks |u_j|.
    boundary = evaluate_after(apply_write(BASE, ALIGNED))
    return {
        "name": "write_align",
        "align_screen": bool(align_screen),
        "stacks": stacks,
        "singles": singles,
        "boundary": boundary,
        "write_norm": WRITE_NORM,
        "align_cut": ALIGN_CUT,
        "write_layer": WRITE_LAYER,
    }


def format_single_rows(board: dict) -> str:
    lines = ["single writes, equal norm"]
    for name in ("orthogonal", "random", "aligned"):
        row = board["singles"][name]
        unscreened = row["unscreened"]
        after = row["after"]
        lines.append(
            f"  {name:<12} |u_j|={row['max_u']:.3f}  {row['verdict']:<5}  "
            f"unscreened downstream {unscreened['down_survived']}/{unscreened['down_total']}  "
            f"after screen {after['down_survived']}/{after['down_total']}"
        )
    boundary = board["boundary"]
    lines.append(
        f"  layer boundary, aligned write applied: "
        f"at-or-below {boundary['below_survived']}/{boundary['below_total']}, "
        f"downstream {boundary['down_survived']}/{boundary['down_total']}"
    )
    return "\n".join(lines)


def format_board(board: dict) -> str:
    flag = "on" if board["align_screen"] else "off"
    stacks = board["stacks"]
    width = 34
    lines = [
        f"SCOREBOARD [write_align screen={flag}]",
        f"  {'stacked writes':<{width}}{STACKED}",
        f"  {'write norm':<{width}}{WRITE_NORM:.2f}",
        f"  {'align cut |u_j|':<{width}}{ALIGN_CUT:.2f}",
        f"  {'write layer':<{width}}{WRITE_LAYER}",
    ]
    for name in ("orthogonal", "random", "aligned"):
        row = stacks[name]
        lines.append(
            f"  {name + ' applied / blocked':<{width}}{row['applied']} / {row['blocked']}"
        )
        lines.append(
            f"  {name + ' downstream survived':<{width}}{row['down_survived']} / {row['down_total']}"
        )
        lines.append(
            f"  {name + ' at-or-below survived':<{width}}{row['below_survived']} / {row['below_total']}"
        )
    return "\n".join(lines)


BLURB = (
    "Write-align: toy linear screen of a proposed memory write by |u_j| "
    "alignment with protected downstream read directions. Equal-norm "
    "orthogonal, random, and aligned rank-one writes at layer 2. "
    "Inspired by the Dec 26, 2026 alphaXiv study \"Which neuron explanations "
    "survive a ROME edit?\" Not a pythia-70m ROME run, not that study's "
    "77.3% / 61.3% figures."
)


def run_write_align_boards(which: str = "both") -> list[dict]:
    modes = {"off": [False], "on": [True], "both": [False, True]}[which]
    print(BLURB)
    boards = []
    for flag in modes:
        board = run_write_align(flag)
        print()
        print(format_single_rows(board))
        print()
        print(format_board(board))
        boards.append(board)
    print()
    return boards
