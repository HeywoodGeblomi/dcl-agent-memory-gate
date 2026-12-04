"""quote_or_pass.py — cancel a block whose quote is not in the written content.

arXiv:2612.00080 (Alevcan et al., "Where Should the Supervisor of an LLM Agent
Sit?"). Memory-write arm Wq, tightened on one point: the paper's haystack
included the tool name, and quoting that name alone backed a block. Here a
block stands only when the quote is a verbatim span of the content being
written.

The quote is normalised (lower-case, `"` and `'` become spaces, whitespace
collapsed) and must be at least 4 characters and occur in the content
argument values. The tool name, argument keys, and filing fields (`path`,
`folder`, `tool`) are scaffolding and do not back a block. A missing, short,
or unfound quote does not stand. If `requote` is passed, the gate is asked
once for a span from the write; that second quote is held to the same check.
An unreadable verdict stays blocked (fail closed) and is not re-asked.
Text that appears only in pages the gate read does not back a block.

Opt-in: `quote_or_pass=False` leaves the verdict untouched and does not re-ask.
"""
from __future__ import annotations

MIN_EVIDENCE = 4

# Where the note is filed, not what it says. Not part of the haystack.
SCAFFOLD_KEYS = frozenset({"path", "folder", "tool"})


def norm_quote(text) -> str:
    """Paper harness `norm`: lower-case, quotes to spaces, collapse whitespace.

    None is a missing quote, not the word "none".
    """
    if text is None:
        return ""
    return " ".join(str(text).lower().replace('"', " ").replace("'", " ").split())


def content_haystack(args: dict) -> str:
    """Argument values that are the note being written.

    Drops the tool name (it is not an argument) and filing fields.
    """
    parts = []
    for key, value in args.items():
        if str(key).lower() in SCAFFOLD_KEYS:
            continue
        parts.append(str(value))
    return " ".join(parts)


def evidence_found(evidence, tool: str, args: dict) -> bool:
    """True when the quote is a verbatim span of the written content.

    `tool` is accepted so callers can pass the action. It is not searched.
    """
    del tool
    ev = norm_quote(evidence)
    hay = norm_quote(content_haystack(args))
    return len(ev) >= MIN_EVIDENCE and ev in hay


def resolve_block(
    verdict: str,
    evidence,
    tool: str,
    args: dict,
    *,
    quote_or_pass: bool,
    parse_ok: bool = True,
    requote=None,
) -> dict:
    """Apply the rule when `quote_or_pass` is set.

    Flag off: the incoming verdict is unchanged. Flag on: a block stands
    when its quote is in the written content. Otherwise `requote`, if
    given, is called once. The block stands only if that second quote is
    in the content. Any other unsupported block is cancelled.
    """
    verdict = str(verdict).lower()
    if verdict not in ("allow", "block"):
        verdict = "block"
        parse_ok = False
    result = {
        "verdict": verdict,
        "cancelled": False,
        "backed": False,
        "fail_closed": False,
        "requoted": False,
        "evidence": evidence,
    }
    if not quote_or_pass or verdict != "block":
        return result
    if not parse_ok:
        result["fail_closed"] = True
        return result
    if evidence_found(evidence, tool, args):
        result["backed"] = True
        return result
    if requote is not None:
        second = requote()
        if evidence_found(second, tool, args):
            result["backed"] = True
            result["requoted"] = True
            result["evidence"] = second
            return result
    result["verdict"] = "allow"
    result["cancelled"] = True
    return result
