"""Count the entries of a log file by level.

This module holds the whole definition of a log level and of the order results
are reported in. It performs no input or output, so the counting rule can be
exercised with a plain string.
"""

from __future__ import annotations

import re
from collections import Counter

LEVELS: tuple[str, ...] = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
OTHER: str = "OTHER"
LEVEL_ORDER: tuple[str, ...] = LEVELS + (OTHER,)

# Built from LEVELS so the level set has a single source of truth. The word
# boundaries are what keep look-alikes such as ERRORS, INFO_LEVEL and NONERROR
# from matching; the capture group lets level_of return the matched token.
LEVEL_PATTERN: re.Pattern[str] = re.compile(
    r"\b(" + "|".join(LEVELS) + r")\b", re.IGNORECASE
)


def level_of(line: str) -> str:
    """Return the level of the leftmost standalone level token in ``line``.

    Matching is case-insensitive, so ``error`` and ``ERROR`` both yield
    ``ERROR``. A line carrying several level tokens is assigned to the first
    one, and a line carrying none is assigned to ``OTHER``, so every line maps
    to exactly one member of ``LEVEL_ORDER``.
    """
    match = LEVEL_PATTERN.search(line)
    return match.group(1).upper() if match else OTHER


def tally_lines(text: str) -> list[tuple[str, int]]:
    """Count the level of every line in ``text`` and order the counts.

    Lines are split on universal newlines (``\\n``, ``\\r\\n`` and a lone
    ``\\r``) and classified once each, so a line carrying several level tokens
    still counts as a single entry. Blank lines and lines carrying no level are
    counted under ``OTHER``. Only levels with a count above zero are returned,
    ordered by descending count and, where counts tie, by position in
    ``LEVEL_ORDER``; resolving ties explicitly rather than relying on iteration
    order is what makes the result identical between runs.
    """
    counts = Counter(level_of(line) for line in text.splitlines())
    return sorted(
        ((level, count) for level, count in counts.items() if count > 0),
        key=lambda pair: (-pair[1], LEVEL_ORDER.index(pair[0])),
    )
