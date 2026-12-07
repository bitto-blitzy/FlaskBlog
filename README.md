# log-tally-cli

Counts the entries in a log file by level: DEBUG, INFO, WARNING, ERROR and CRITICAL.

## Requirements

`python3` is the only requirement, and no packages need to be installed to run the tool: it uses the Python standard library only.

## Usage

Run the command from the repository root, naming the log file to tally:

```console
$ PYTHONPATH=src python -m log_tally_cli tally <logfile>
```

On success it prints one line per log level found, in the form `<LEVEL> <count>`, and exits with status 0. Rows are ordered by descending count, and levels with equal counts follow the fixed order DEBUG, INFO, WARNING, ERROR, CRITICAL, OTHER, so the same file always prints the same lines. A level with no matching lines is left out rather than printed as a zero, and a file with no lines prints nothing and still exits with status 0.

Every line counts once, under the level of the leftmost level name on it that stands alone as a word. Matching ignores case, so `error` counts as `ERROR`, while `ERRORS` and `INFO_LEVEL` contain no free-standing level name. A line carrying more than one level name belongs to the first of them, and a line that carries no level name at all, a blank line among them, is counted under `OTHER`.

Given a file named `app.log` holding:

```text
2024-06-01T09:15:02Z INFO Application starting
2024-06-01T09:15:03Z DEBUG Loaded 12 configuration keys
2024-06-01T09:17:45Z error Failed to reach upstream cache
  at com.example.cache.CacheClient.connect(CacheClient.java:41)
2024-06-01T09:18:02Z ERROR Upstream cache unreachable after 3 retries
```

the command prints:

```console
$ PYTHONPATH=src python -m log_tally_cli tally app.log
ERROR 2
DEBUG 1
INFO 1
OTHER 1
```

The lowercase `error` on the third line counts as `ERROR`, which is why that row reads 2, and the indented stack-trace line carries no level name, which is where `OTHER 1` comes from.

A file that cannot be read prints a single line to standard error and exits with status 1:

```console
$ PYTHONPATH=src python -m log_tally_cli tally no-such-file.log
log-tally-cli: error: cannot read 'no-such-file.log': No such file or directory
$ echo $?
1
```

The quoted path is the path as typed. A usage error, such as a missing subcommand or a missing file argument, is reported by the argument parser with status 2.

## Testing

Install the test runner, at version 9.0.3 or newer:

```console
$ python -m pip install "pytest>=9.0.3"
```

That floor is not optional: pytest releases before 9.0.3 build their root temporary directory from the predictable path `/tmp/pytest-of-{user}` (CVE-2025-71176), and the fixture directories the suite writes into are created under it. pytest 9 requires Python 3.10 or newer and no 8.x release carries the fix, so run the suite with a Python 3.10 or newer interpreter; the tool itself still runs on any Python 3.

Run the suite from the repository root:

```console
$ PYTHONPATH=src python -m pytest
```

The suite covers the three paths the tool promises: the success path, the `OTHER` bucket and the missing-file error.
