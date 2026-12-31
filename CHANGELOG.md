# Changelog

Versions before 0.4.0 are described in the
[GitHub releases](https://github.com/YanpengQi7/flake8-tmo/releases).

## 0.6.2 (December 31, 2026)

Fixed:

- The lowest version is now also found in a `requirements.txt` in UTF-16 or with a byte order
  mark. `pip freeze > requirements.txt` in the PowerShell that comes with Windows writes UTF-16.
- On Windows, `exclude` accepts backslashes (`src\gen`) and ignores upper and lower case, as in
  flake8. Before, `src\gen` excluded nothing, and so did `src/gen` if the directory to check was
  given as `c:\...` and the current one is `C:\...`.
- On Windows, `--format=github` writes paths that GitHub can find: with slashes, and names such
  as `café.py` in UTF-8. `--format=sarif` writes a valid address for a file outside the current directory.
- On Windows, closing the output early, as in `flake8-tmo . | head`, no longer shows a traceback.
- The hint about tests now has double quotes. With single quotes, cmd.exe on Windows skipped only some of them.

Docs:

- The README is much shorter. The details are now in `docs/`: the command, the rules, the
  results in real projects, and a comparison with other linters, now with precli.

## 0.6.1 (December 31, 2026)

Fixed:

- `proxy("close")()` and `proxy("transport")` on an `xmlrpc.client.ServerProxy` are no longer
  reported as if they made another `ServerProxy`.
- `create_engine(f"{driver}://h/db?charset=utf8")` is no longer reported as a MySQL connection.
  The driver is not known, so there is only the optional `TMO902`, as for a URL without options.
- `self.url` is not followed if the file has a method or property with that name, because a
  property can change the URL.

## 0.6.0 (December 31, 2026)

New:

- A URL in a variable is checked like one in the call itself: `URL = "postgresql://h/db"`
  and then `psycopg2.connect(URL)`. This needs exactly one assignment, which certainly
  reaches the call: a module constant, a local variable, or `self.url` in the same method.
  Before, such a call was only reported as the optional `TMO902`.
- A rule for pinotdb, the client for Apache Pinot (`TMO206`).
- `TMO501` also reports `xmlrpc.client.ServerProxy` without a `transport`.

Fixed:

- `urlopen(url)` is no longer reported if `url` is such a variable with a `file:` URL.
- `redis = cast(Any, None)` after `except ImportError` no longer hides the calls of that
  library. It is read like `redis = None`.

## 0.5.1 (December 31, 2026)

Fixed:

- `settimeout()`, or a `timeout` attribute that is set afterwards, also hid other calls
  whose result had the same name, for example in another branch, or before the name got a
  new value. Now it counts only for the client that the name holds at that line.
- It also hid a call if it came too late: after `recv()`, or after `request()` or
  `connect()` of an `HTTPConnection`, which has made its socket by then.
- SQLAlchemy with PyMySQL or asyncmy and `read_default_file` is reported again. These
  drivers read other settings from the file, but not `read_timeout`.

## 0.5.0 (December 31, 2026)

New:

- A rule for influxdb, the client for InfluxDB 1.x (`TMO405`).
- `TMO501` also reports `urllib.request.urlretrieve` and `build_opener().open`, and `TMO204`
  reports the `MySQLConnectionPool` of mysql-connector.
- The redis-py and SQLAlchemy versions are also read from `setup.py`.
- If no project file gives a lowest version, the summary says how many calls depend on it.
- `--format=sarif` for GitHub code scanning.

Fixed:

- `ldap3.Connection` with the fake strategies `MOCK_SYNC` and `MOCK_ASYNC` is no longer
  reported.
- A urllib3 pool that is only an argument of an urllib3 exception is no longer reported.
- `socket.create_connection` is no longer reported if `settimeout()` follows, or if nothing
  reads from the socket, as in `create_connection(address).close()`.
- `HTTPConnection` and `httplib2.Http` are no longer reported if the code sets their
  `timeout` attribute afterwards.
- `urlopen("file://" + path)` and `urlopen(path.as_uri())` are no longer reported.
- `with closing(FTP()) as ftp` is understood, so its `connect()` is checked.
- psycopg2 with `service=`, and SQLAlchemy with `read_default_file` or `option_files`, are
  no longer reported: the file can set the timeout.
- pymongo options are found in any case, such as `sockettimeoutms=5000`.
- A timeout given by position to `IMAP4_SSL` or `POP3_SSL` (up to Python 3.11) is found.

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
