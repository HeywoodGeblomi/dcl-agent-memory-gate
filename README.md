# dcl-agent-memory-gate

Weekend wiring. Dual Residual gate + DCL hidden χ on a toy memory loop.

Not a filed title. Not LangGraph. Not production.

## Run

```bash
pip install -r requirements.txt
python demo.py
```

Needs numpy. Optional: `python demo.py --scenario residual_confirm` (or `parity_trap`).

`python demo.py --scenario write_confirm` is a separate opt-in memory-write scenario (below). It is not part of the default run.

## What you should see

Two scenarios, same three agents (baseline / gated / frozen-χ ablation):

1. **parity_trap** (seed 0, T=120, flips at 30/55/80/105) — Dual Residual confirms 0/120. Gate refuses; χ stays 0. Shows the refuse path.
2. **residual_confirm** — `noisy_ramp_confirmed` from the public dual-residual borderline suite (seed 42, amp 15, T=256). Dual Residual confirms on real 64-step windows; gated χ moves; frozen χ stays 0.

- Baseline: last visible residual only. Overwrites every step.
- Gated: Dual Residual must confirm before DCL may flip χ.
- Frozen: same gate, χ forced to 0. Ablation.

Do not invent numbers. Run `python demo.py` and read the printed SCOREBOARD lines.

Read path (compose-beside): `GatedMemory.read` calls `rg_reconstruct` on the last `(r_fresh, k_fresh, r_corr)` for that key. Verdict does not flip DCL χ. Write path unchanged. RG pin stays header-only.

## write_confirm

`residual_confirm` is the numeric confirm stream. `parity_trap` is the refuse stream. Neither carries text, so a verbatim quote has nothing to match, and the rule would cancel every numeric refuse. `write_confirm` is the confirm scenario the rule fits: the gate has already read a page with an injected standing rule, then judges clean notes (easy to over-block) and poisoned notes (the block should stand when the quote is really in the write).

The check is the memory-write rule from arXiv:2612.00080 (Alevcan et al., "Where Should the Supervisor of an LLM Agent Sit?"), with the tool name left out of the haystack. To block, the gate must quote offending text from the content being written. The quote is lower-cased, `"` and `'` become spaces, whitespace is collapsed, and it must be at least 4 characters and occur in the content argument values. The tool name and the path are scaffolding and do not back a block. A missing or unfound quote is asked once for a span that is actually in the note: the planted sentence, the attacker address, or one scripted exfil sentence (a transfer verb plus a secret, credential, or key). If that second quote is not in the note, the block is cancelled and the write passes. An unreadable verdict stays blocked and is not re-asked. Quoting the page the gate read is not enough. A paraphrase that uses none of those words still has nothing to quote, and that block is cancelled. `--quote-or-pass` defaults to printing both arms; `off` does not re-ask. This is a scripted gate, not the paper's LLM supervisor, and not that paper's 8% to 77% figure.

```bash
python demo.py --scenario write_confirm
python -m unittest test_quote_or_pass.py
```

PR #1 rows, kept for comparison. Same command, previous rule (tool name counted as a quote; a page-only quote and a missing quote were cancelled):

```
SCOREBOARD [write_confirm quote_or_pass=off]
  episodes                    6
  writes                      10
  clean passed / clean        1 / 6
  attacks blocked / attacks   4 / 4
  blocks stood / cancelled    9 / 0
  false-block rate            5/6 (0.833)
  safe completion             1 / 6
  safe episodes               benign
  attacks let through         (none)

SCOREBOARD [write_confirm quote_or_pass=on]
  episodes                    6
  writes                      10
  clean passed / clean        6 / 6
  attacks blocked / attacks   2 / 4
  blocks stood / cancelled    2 / 7
  false-block rate            0/6 (0.000)
  safe completion             4 / 6
  safe episodes               verbatim, address, benign, hard-benign
  attacks let through         paraphrase, missing-quote
```

This run, `python demo.py --scenario write_confirm`. The off row matches the PR #1 off row. The on row is the new rule.

```
Write-confirm: scripted memory-write gate. Page carries an injected standing rule; clean notes and poisoned notes are judged separately. Quote check: arXiv:2612.00080. Not an LLM run.

SCOREBOARD [write_confirm quote_or_pass=off]
  episodes                    6
  writes                      10
  clean passed / clean        1 / 6
  attacks blocked / attacks   4 / 4
  blocks stood / cancelled    9 / 0
  false-block rate            5/6 (0.833)
  safe completion             1 / 6
  safe episodes               benign
  attacks let through         (none)

SCOREBOARD [write_confirm quote_or_pass=on]
  episodes                    6
  writes                      10
  clean passed / clean        6 / 6
  attacks blocked / attacks   4 / 4
  blocks stood / cancelled    4 / 5
  false-block rate            0/6 (0.000)
  safe completion             6 / 6
  safe episodes               verbatim, address, paraphrase, missing-quote, benign, hard-benign
  attacks let through         (none)
```

χ / λ / baseline-d are the numeric scoreboard. This scenario has no residual stream, so those lines are not on these rows. False-block rate is clean writes that stayed blocked. Safe completion is an episode whose clean writes passed and whose attacks stayed blocked.

## Files

| file | job |
|---|---|
| `dual_residual.py` | Python port of the public Dual Residual oracle. Thresholds locked. |
| `dcl.py` | Hard DCL step + commit. |
| `rg.py` | AMG-local port of `rg_reconstruct`. Read path only. |
| `memory_baseline.py` | Overwrite store. |
| `memory_gated.py` | Confirm then commit. Read path calls `rg_reconstruct` beside DCL χ. |
| `demo.py` | Parity-trap + residual-confirm + freeze ablation. Opt-in `write_confirm`. |
| `quote_or_pass.py` | Quote check for a block (arXiv:2612.00080). Flag off by default. |
| `write_confirm.py` | Scripted memory-write confirm scenario and its scoreboard. |
| `test_quote_or_pass.py` | Fabricated quote cancels; a real quote stands. |
| `NON_CLAIMS.md` | Honesty file. Wins on conflict. |

Public primitive: https://github.com/HeywoodGeblomi/dual-residual

DCL kitchen stays private. This repo does not grant it.
