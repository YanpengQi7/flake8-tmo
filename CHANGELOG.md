# Changelog

Versions before 0.4.0 are described in the
[GitHub releases](https://github.com/YanpengQi7/flake8-tmo/releases).

## 0.5.0 (not released yet)

New:

- A rule for influxdb, the client for InfluxDB 1.x (`TMO405`).
- `--format=sarif` for GitHub code scanning.

Fixed:

- `ldap3.Connection` with the fake strategies `MOCK_SYNC` and `MOCK_ASYNC` is no longer
  reported.
- A urllib3 pool that is only an argument of an urllib3 exception is no longer reported.

Docs:

- `evidence/scan_verdicts.md` says for each of the 92 reports of the scan whether it was
  right.

## 0.4.0 (December 30, 2026)

New:

- Rules for urllib3 (`TMO402`), httplib2 (`TMO403`), websocket-client (`TMO404`) and
  ldap3 (`TMO502`). Each was measured first, see `docs/measurements.md`.
- The command reads `[tool.flake8-tmo]` from `pyproject.toml`. `--isolated` turns
  this off.
- `--format=github` and `--format=json`.
- The summary says how many problems are in tests, and how to skip those.

Changed:

- The GitHub Action runs the `flake8-tmo` command, not flake8. It no longer reads the
  flake8 configuration. Put `exclude` and `ignore` in `[tool.flake8-tmo]` instead.
- `flake8-tmo` stops with exit code 2 if the `pyproject.toml` it looks at for settings
  is not valid TOML.
