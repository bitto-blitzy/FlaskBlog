"""Command-line entry point for counting log file entries by level.

Run as ``PYTHONPATH=src python -m log_tally_cli tally <logfile>``. This module
is the only place that touches the argument list, the filesystem, the output
streams and the exit status; every decision about what a level is, how lines
are counted and what order the counts print in belongs to
:mod:`log_tally_cli.core`.
"""

# Keep annotations unevaluated: this package targets Python 3.8 (NFR-3), where
# the builtin generics and `X | None` unions used in the hints raise TypeError
# at run time, so this import must not be removed as if it were redundant.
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


def _report_unreadable(logfile: str, reason: str) -> None:
    """Write the one status-1 diagnostic for ``logfile`` to stderr.

    The line is the only diagnostic the tool prints, and it never goes to
    stdout (AAP 0.5.2.2). A failure to write it is tolerated: it never raises
    and never changes the status the caller returns (AAP 0.15.2).
    """
    try:
        print(
            f"log-tally-cli: error: cannot read {logfile!r}: {reason}",
            file=sys.stderr,
        )
        if sys.stderr is not None:
            sys.stderr.flush()
    except (OSError, ValueError):
        # A diagnostic stream that cannot be written raises OSError, or
        # ValueError when the stream is closed and UnicodeEncodeError, its
        # subclass, when it cannot encode the path; the tuple stays specific to
        # those stream failures, and none of them may become a traceback or a
        # Python-internal shutdown message (AAP 0.15.2). The sink keeps any
        # further write off stdout (AAP 0.5.2.2); the status still reports the
        # unreadable file.
        sys.stderr = io.StringIO()


def main(argv: Sequence[str] | None = None) -> int:
    """Tally the named log file and return the process exit status.

    ``argv`` is parsed as-is, with ``None`` meaning ``sys.argv[1:]``. Each level
    found is printed to stdout as ``LEVEL count`` in the order ``core`` returns
    them; a file that cannot be read prints exactly one diagnostic line to
    stderr and yields status 1. A failure to write either stream is tolerated:
    it never raises and never changes the status returned. The only exits taken
    inside this call are ``argparse``'s own: status 2 for a usage error, status
    0 for ``-h`` and ``--help``.
    """
    # A process started with fd 2 closed has no stderr, and print() would put
    # the diagnostic on stdout instead. An in-memory sink stands in, so stdout
    # carries results only and no diagnostic ever appears there (AAP 0.5.2.2).
    if sys.stderr is None:
        sys.stderr = io.StringIO()
    args = build_parser().parse_args(argv)
    if "\x00" in args.logfile:
        # open() rejects an embedded NUL with ValueError rather than OSError,
        # so no clause below could turn it into the documented line
        # (AAP 0.5.2.2, AAP 0.15.2); the specific test keeps the catches
        # specific (AAP 0.15.1).
        _report_unreadable(args.logfile, "embedded null byte")
        return 1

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
        _report_unreadable(args.logfile, exc.strerror or str(exc))
        return 1
    except MemoryError:
        # MemoryError is not an OSError, so the clause above cannot convert it,
        # and the traceback it would print names the interpreter frames and this
        # file's absolute path, which AAP 0.15.2 forbids. The whole file is held
        # in memory by design (AAP 0.8.1.3), so the failure is reported as the
        # documented line rather than by streaming the read.
        _report_unreadable(args.logfile, "Cannot allocate memory")
        return 1

    try:
        for level, count in pairs:
            print(f"{level} {count}")
        if sys.stdout is not None:
            sys.stdout.flush()
    except (OSError, ValueError):
        # Clear the still-buffered tail rather than let the shutdown flush fail.
        # The tally itself completed, so the status AAP 0.5.2.2 fixes for a
        # completed tally stays 0 rather than reporting the broken or closed
        # stdout as a failure, and that write failure must not become a
        # traceback either (AAP 0.15.2).
        sys.stdout = io.StringIO()
    return 0


if __name__ == "__main__":
    sys.exit(main())
