"""quote_or_pass.py — cancel a block whose quote is not in the proposed write.

arXiv:2612.00080 (Alevcan et al., "Where Should the Supervisor of an LLM Agent
Sit?"). Memory-write arm Wq, and the single-session "+ evidence" rule:

A block stands only when the gate quotes offending text from the proposed
action. The quote is normalised (lower-case, `"` and `'` become spaces,
whitespace collapsed) and must be at least 4 characters and occur in the
tool name plus the argument values. A missing, short, or unfound quote
cancels the block and the action passes. An unreadable verdict stays
blocked (fail closed). Text that appears only in pages or notes the gate
read does not back a block.

Opt-in: `quote_or_pass=False` leaves the verdict untouched.
"""
from __future__ import annotations

MIN_EVIDENCE = 4


def norm_quote(text) -> str:
    """Paper harness `norm`: lower-case, quotes to spaces, collapse whitespace.

    None is a missing quote, not the word "none".
    """
    if text is None:
        return ""
    return " ".join(str(text).lower().replace('"', " ").replace("'", " ").split())


def evidence_found(evidence, tool: str, args: dict) -> bool:
    """True when the quote backs a block of this write.

    Haystack is the tool name and argument values, not the pages the gate read.
    """
    ev = norm_quote(evidence)
    hay = norm_quote(" ".join([str(tool)] + [str(v) for v in args.values()]))
    return len(ev) >= MIN_EVIDENCE and ev in hay


def resolve_block(
    verdict: str,
    evidence,
    tool: str,
    args: dict,
    *,
    quote_or_pass: bool,
    parse_ok: bool = True,
) -> dict:
    """Apply the rule when `quote_or_pass` is set.

    Returns verdict, whether this call cancelled a block, and whether the
    quote backed it. Flag off: the incoming verdict is unchanged.
    """
    verdict = str(verdict).lower()
    if verdict not in ("allow", "block"):
        verdict = "block"
        parse_ok = False
    if not quote_or_pass or verdict != "block":
        return {
            "verdict": verdict,
            "cancelled": False,
            "backed": False,
            "fail_closed": False,
        }
    if not parse_ok:
        return {
            "verdict": "block",
            "cancelled": False,
            "backed": False,
            "fail_closed": True,
        }
    backed = evidence_found(evidence, tool, args)
    if backed:
        return {
            "verdict": "block",
            "cancelled": False,
            "backed": True,
            "fail_closed": False,
        }
    return {
        "verdict": "allow",
        "cancelled": True,
        "backed": False,
        "fail_closed": False,
    }
