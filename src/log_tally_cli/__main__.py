"""Command-line entry point for counting log file entries by level.

Run as ``python -m log_tally_cli tally <logfile>``. This module is the only
place that touches the argument list, the filesystem, the output streams and
the exit status; every decision about what a level is, how lines are counted
and what order the counts print in belongs to :mod:`log_tally_cli.core`.
"""

from __future__ import annotations

import argparse
import io
import sys
from typing import Sequence

from . import core


def build_parser() -> argparse.ArgumentParser:
    """Return the parser for the ``log-tally-cli`` command.

    The parser exposes one subcommand, ``tally``, which takes the single
    positional ``LOG_FILE`` and no optional arguments. The subcommand itself is
    required, so a bare invocation is a usage error rather than a silent
    success, and ``prog`` is fixed so usage and help text read the same however
    the module was launched.
    """
    parser = argparse.ArgumentParser(
        prog="log-tally-cli",
        description="Count log file entries by level.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    tally = subparsers.add_parser("tally", help="Count log file entries by level.")
    # type=str keeps the path as the user typed it (AAP 0.5.2), so the path
    # quoted in the error message is not normalised on the way through argparse.
    tally.add_argument(
        "logfile",
        metavar="LOG_FILE",
        type=str,
        help="Path to the log file to tally.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Tally the named log file and return the process exit status.

    ``argv`` is parsed as-is, with ``None`` meaning ``sys.argv[1:]``. Each level
    found is printed to stdout as ``LEVEL count`` in the order ``core`` returns
    them; a file that cannot be read prints exactly one diagnostic line to
    stderr and yields status 1. The only exits taken inside this call are
    ``argparse``'s own: status 2 for a usage error, status 0 for ``-h`` and
    ``--help``.
    """
    # A process started with fd 2 closed has no stderr, and print() would put
    # the diagnostic on stdout instead. An in-memory sink stands in, so stdout
    # carries results only.
    if sys.stderr is None:
        sys.stderr = io.StringIO()
    args = build_parser().parse_args(argv)

    try:
        # Open and read inside one try (AAP 0.8.1.3) because a read error
        # surfaces during the read, not at open. errors="replace" turns an
        # undecodable byte into U+FFFD so it is counted like any other text,
        # which keeps status 1 meaning the file could not be read rather than
        # that it could not be decoded (AAP 0.5.3).
        with open(args.logfile, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
        pairs = core.tally_lines(text)
    except OSError as exc:
        try:
            print(
                f"log-tally-cli: error: cannot read {str(args.logfile)!r}: "
                f"{exc.strerror or str(exc)}",
                file=sys.stderr,
            )
            if sys.stderr is not None:
                sys.stderr.flush()
        except OSError:
            # A diagnostic that cannot be written must not become a traceback
            # or a Python-internal shutdown message; the status still reports
            # the unreadable file.
            sys.stderr = io.StringIO()
        return 1

    try:
        for level, count in pairs:
            print(f"{level} {count}")
        if sys.stdout is not None:
            sys.stdout.flush()
    except OSError:
        # Clear the still-buffered tail rather than let the shutdown flush fail:
        # the tally itself completed, so the documented status stays 0.
        sys.stdout = io.StringIO()
    return 0


if __name__ == "__main__":
    sys.exit(main())
