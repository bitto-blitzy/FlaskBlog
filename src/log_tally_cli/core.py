"""Count the entries of a log file by level.

This module holds the whole definition of a log level and of the order results
are reported in. It performs no input or output, so the counting rule can be
exercised with a plain string.
"""

# Keep annotations unevaluated: this package targets Python 3.8 (NFR-3), where
# the builtin generics and `X | None` unions used in the hints raise TypeError
# at run time, so this import must not be removed as if it were redundant.
from __future__ import annotations

import re
from collections import Counter

LEVELS: tuple[str, ...] = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
OTHER: str = "OTHER"
LEVEL_ORDER: tuple[str, ...] = LEVELS + (OTHER,)

# Built from LEVELS so the level set has a single source of truth (AAP 0.8.1.2).
# The word boundaries keep look-alikes such as ERRORS, INFO_LEVEL and NONERROR
# from matching (AAP 0.5.3); the capture group lets level_of return the token.
LEVEL_PATTERN: re.Pattern[str] = re.compile(
    r"\b(" + "|".join(map(re.escape, LEVELS)) + r")\b", re.IGNORECASE
)


def level_of(line: str) -> str:
    """Return the level of the leftmost standalone level token in ``line``.

    Matching is case-insensitive, so ``error`` and ``ERROR`` both yield
    ``ERROR``. A line carrying several level tokens is assigned to the first
    one, and a line carrying none is assigned to ``OTHER``, so every line maps
    to exactly one member of ``LEVEL_ORDER`` (AAP 0.5.3, 0.8.1.2).
    """
    match = LEVEL_PATTERN.search(line)
    if match is None:
        return OTHER
    token = match.group(1)
    label = token.upper()
    if label in LEVELS:
        return label
    # re.IGNORECASE folds a few non-ASCII letters onto ASCII ones -- U+0130 (İ)
    # is the only one that completes a level name -- and str.upper() cannot undo
    # that fold (AAP 0.5.3), so take the level whose own spelling the matched
    # token satisfies.
    for level in LEVELS:
        if re.fullmatch(re.escape(level), token, re.IGNORECASE):
            return level
    return OTHER


def tally_lines(text: str) -> list[tuple[str, int]]:
    """Count the level of every line in ``text`` and order the counts.

    Lines are split on universal newlines only (``\\n``, ``\\r\\n`` and a lone
    ``\\r``; no other Unicode line boundary ends a line) and classified once
    each, so a line carrying several level tokens still counts as a single
    entry. Blank lines and lines carrying no level are counted under ``OTHER``.
    Only levels with a count above zero are returned, ordered by descending
    count and, where counts tie, by position in ``LEVEL_ORDER``; resolving ties
    explicitly rather than relying on iteration order is what makes the result
    identical between runs (AAP 0.5.3, NFR-5).
    """
    # AAP 0.5.3: only \n, \r\n and a lone \r end a line. str.splitlines() would
    # also break at \v, \f, \x1c-\x1e, \x85, U+2028 and U+2029 and count one
    # entry twice, so normalise the universal newlines and drop the empty piece
    # a terminating newline leaves behind.
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines[-1] == "":
        lines.pop()
    counts = Counter(level_of(line) for line in lines)
    return sorted(
        ((level, count) for level, count in counts.items() if count > 0),
        key=lambda pair: (-pair[1], LEVEL_ORDER.index(pair[0])),
    )
