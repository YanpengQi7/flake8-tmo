# The command

```console
flake8-tmo .                                # this directory
flake8-tmo src scripts/job.py               # some files and directories
flake8-tmo . --exclude=tests,'*_pb2.py'     # skip by name or path
flake8-tmo . --extend-select=TMO902         # also report an optional code
flake8-tmo . --ignore=TMO501                # leave a code out
flake8-tmo . --min-versions=redis=7.4       # set the redis-py version yourself
```

- In a directory it checks every `*.py` file, except in virtual environments,
  `site-packages`, `node_modules`, `.git`, `.tox` and similar directories. A path
  you name yourself is always checked.
- flake8 settings do not apply here. It has its own, see below.
- Tests are checked too. In [the 32 scanned projects](real-projects.md), 210 of the 318 reports of a run
  without `--exclude` were in tests. To leave them out, use
  `--exclude='tests,test,test_*.py,*_test.py,conftest.py'`.
- Findings go to stdout, the summary and errors to stderr.

| Exit code | Meaning |
|---|---|
| 0 | no problems found |
| 1 | problems found |
| 2 | something could not be checked: a missing path, a directory without Python files, a file that cannot be read or parsed, or a bad option |

One bad file does not stop the run. The other files are still checked, and the
exit code is 2.

## Settings and output formats

These need version 0.4.0 or later.

Settings can be in `pyproject.toml`. The command uses the nearest one that has this
table, in the current directory or above it, up to the root of the repository:

```toml
[tool.flake8-tmo]
exclude = ["tests", "*_pb2.py"]
ignore = ["TMO501"]
extend-select = ["TMO902"]
min-versions = ["redis=7.4"]
```

Options on the command line are added to these. `--isolated` ignores the table.

- `--format=github` prints annotations that GitHub Actions shows next to the code.
- `--format=json` prints one object with `findings`, `errors` and `files_checked`.
- `--format=sarif` (0.5.0) is for GitHub code scanning. There you can dismiss a
  report, and a pull request shows only the new ones. For private repositories GitHub
  asks for a paid plan.

```yaml
permissions:
  contents: read
  security-events: write
steps:
  - uses: actions/checkout@v5
  - uses: astral-sh/setup-uv@v7
  - run: uvx flake8-tmo . --format=sarif > flake8-tmo.sarif || test $? = 1
  - uses: github/codeql-action/upload-sarif@v4
    with:
      sarif_file: flake8-tmo.sarif
```

## The pre-commit hook and the GitHub Action

The [README](../README.md#with-flake8-pre-commit-or-github-actions) shows how to set them up.

The hook and the action also fail on a file that cannot be read or parsed, so a
wrong path or a syntax error does not look like a pass. The hook runs flake8 and
reads its configuration. The action does the same in 0.3.1; from 0.4.0 on it runs
the command, so it reads `[tool.flake8-tmo]` instead.
