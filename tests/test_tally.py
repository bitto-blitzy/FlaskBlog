"""Tests for the ``log_tally_cli`` command-line tool.

The three cases are the ones the tool promises: the success path, the ``OTHER``
bucket for lines carrying no level, and the error for a file that cannot be read.
"""

import errno
import os

from log_tally_cli.__main__ import main


def test_tally_prints_one_line_per_level_most_frequent_first(tmp_path, capsys):
    """Print one row per level found, most frequent first; ties follow LEVEL_ORDER.

    ``LEVEL_ORDER`` is DEBUG, INFO, WARNING, ERROR, CRITICAL, OTHER, so the tied
    ``OTHER`` row ranks after ``CRITICAL`` rather than among the severities.
    """
    path = tmp_path / "app.log"
    path.write_text(
        "2024-06-01T09:15:02Z INFO Application starting\n"
        "2024-06-01T09:15:03Z DEBUG Loaded 12 configuration keys\n"
        "2024-06-01T09:17:45Z error Failed to reach upstream cache\n"
        "  at com.example.cache.CacheClient.connect(CacheClient.java:41)\n"
        "2024-06-01T09:18:02Z ERROR Upstream cache unreachable after 3 retries",
        encoding="utf-8",
    )

    status = main(["tally", str(path)])
    captured = capsys.readouterr()

    assert status == 0
    assert captured.out.splitlines() == ["ERROR 2", "DEBUG 1", "INFO 1", "OTHER 1"]
    assert captured.err == ""


def test_unmatched_lines_are_counted_under_other(tmp_path, capsys):
    """Count blank, unlevelled and look-alike lines under OTHER, one per line."""
    path = tmp_path / "mixed.log"
    path.write_text(
        "INFO a\n\nno level here\nERRORS found\n2024 INFO user saw ERROR\n",
        encoding="utf-8",
    )

    status = main(["tally", str(path)])
    captured = capsys.readouterr()

    assert status == 0
    # OTHER precedes INFO because rows are ordered by descending count (AAP 0.5.3).
    assert captured.out.splitlines() == ["OTHER 3", "INFO 2"]
    assert captured.err == ""


def test_missing_file_exits_1_with_message(tmp_path, capsys):
    """Report an unreadable file as status 1 and one stderr line, with no stdout."""
    missing = tmp_path / "no-such-file.log"

    status = main(["tally", str(missing)])
    captured = capsys.readouterr()

    assert status == 1
    assert "cannot read" in captured.err
    assert repr(str(missing)) in captured.err
    assert captured.out == ""
    assert len(captured.err.splitlines()) == 1
    # The line is the whole message: the program prefix, the quoted path and the
    # operating system's reason for the failure (AAP 0.5.2.2).
    assert captured.err.splitlines() == [
        f"log-tally-cli: error: cannot read {str(missing)!r}: {os.strerror(errno.ENOENT)}"
    ]
