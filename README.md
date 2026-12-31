# flake8-tmo

Finds database, Redis and network clients created without a timeout, where the
library's default is to wait forever. Run it as a command on any project, or as
a flake8 plugin.

![A program hangs, flake8-tmo finds the line, and a timeout fixes it](https://raw.githubusercontent.com/YanpengQi7/flake8-tmo/main/docs/demo.gif)

```python
# app.py
import asyncpg
import psycopg2

db = psycopg2.connect(host="db.internal", dbname="app")


async def main():
    pool = await asyncpg.create_pool("postgresql://db.internal/app")
```

```console
$ uvx flake8-tmo .
app.py:5:6: TMO202 psycopg2.connect without connect_timeout can block forever while connecting (for example, add connect_timeout=5)
app.py:9:18: TMO201 asyncpg.create_pool without command_timeout: queries can block forever (for example, add command_timeout=60)
2 problems in 1 file.
```

That needs [uv](https://docs.astral.sh/uv/) and nothing else: no install, no
configuration, and it does not matter which linter the project uses.

It only reads the syntax tree. It never imports or runs your code.

## Why

A server that refuses connections gives you an error at once. A server that
hangs without closing the socket (a frozen process, a proxy that lost its
backend) gives you nothing, and a client with no timeout waits for as long as
that lasts.

The linters you may already use check this only for `requests` and a few more
calls. I ran them on one file with these calls, all without a timeout:

| Call | ruff 0.17.8 `S113` | bandit 1.9.4 `B113` | pylint 4.2.1 `missing-timeout` | flake8-timeout 2.0.0 | flake8-tmo |
|---|---|---|---|---|---|
| `requests.get` | yes | yes | yes | yes | no, use one of the others |
| `urllib.request.urlopen` | no | no | no | yes | yes |
| `smtplib`, `httplib2`, `urllib3.PoolManager` | no | no | no | no | yes |
| `redis`, `psycopg2`, `asyncpg`, `pymongo` | no | no | no | no | yes |
| SQLAlchemy `create_engine` | no | no | no | no | yes |

pylint and flake8-timeout can be given more functions, but they look for an
argument named `timeout`. Database clients use other names (`connect_timeout`,
`command_timeout`, `socketTimeoutMS`), some of them accept it in the URL, and some
versions have a safe default. This tool knows these differences. Every rule
is based on [a measurement](https://github.com/YanpengQi7/flake8-tmo/blob/main/docs/measurements.md)
of the client against a server that stopped answering.

## What it found in real projects

I ran the code of these projects against a local server that stops answering but
keeps the connection open. Every call was still waiting when I stopped it:

| Project | Reported line | Still waiting after |
|---|---|---|
| Airflow FTP provider 3.16.3, `FTPHook` and `FTPSHook` | [`ftp.py:92`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/ftp/src/airflow/providers/ftp/hooks/ftp.py#L92), [`:333`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/ftp/src/airflow/providers/ftp/hooks/ftp.py#L333), [`:337`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/ftp/src/airflow/providers/ftp/hooks/ftp.py#L337) | 2 min |
| Airflow IMAP provider 3.13.2, `ImapHook` | [`imap.py:113`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/imap/src/airflow/providers/imap/hooks/imap.py#L113), [`:115`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/imap/src/airflow/providers/imap/hooks/imap.py#L115), [`:118`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/imap/src/airflow/providers/imap/hooks/imap.py#L118), [`:120`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/imap/src/airflow/providers/imap/hooks/imap.py#L120) | 2 min |
| Dagster 1.13.35, failure alerts by mail | [`alert.py:61`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/dagster/dagster/_utils/alert.py#L61), [`:76`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/dagster/dagster/_utils/alert.py#L76) | 2 min |
| dagster-mysql 0.29.35, `wait_for_connection` | [`utils.py:159`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/libraries/dagster-mysql/dagster_mysql/utils.py#L159) | 2 min |
| Feast 0.69.0, MySQL online store | [`mysql.py:51`](https://github.com/feast-dev/feast/blob/9fecb8b0aa6866b78e7ab542c3690099609b300c/sdk/python/feast/infra/online_stores/mysql_online_store/mysql.py#L51) | 2 min |
| Great Expectations 1.25.0, `EmailAction` | [`actions.py:915`](https://github.com/great-expectations/great_expectations/blob/8af0e83b93a538f6a7e6438efdaa892ad2fb4f00/great_expectations/checkpoint/actions.py#L915) | 2 min |
| prefect-email 0.5.2, `get_server` | [`credentials.py:204`](https://github.com/PrefectHQ/prefect/blob/8bf3b6013874753e0f6ec2883747a64369e9259b/src/integrations/prefect-email/prefect_email/credentials.py#L204) | 2 min |
| llama-index-readers-remote 0.7.0 | [`base.py:74`](https://github.com/run-llama/llama_index/blob/84453fa82764fb8053e4ab9e32d68be486f1230d/llama-index-integrations/readers/llama-index-readers-remote/llama_index/readers/remote/base.py#L74) | 2 min |

[`run_projects.py`](https://github.com/YanpengQi7/flake8-tmo/blob/main/evidence/run_projects.py)
repeats all rows with the released packages and prints the line that is still
waiting. This shows that a call can hang, not how often it does.
Something around it, such as a job timeout, may still end it.

I have proposed fixes for some of them:
[Airflow](https://github.com/apache/airflow/pull/80116) (FTP),
[Dagster](https://github.com/dagster-io/dagster/pull/34722) (mail alerts),
[Prefect](https://github.com/PrefectHQ/prefect/pull/24753) and
[Feast](https://github.com/feast-dev/feast/pull/7569). All four were open and
not merged on December 31, 2026.

All rows except Airflow come from running the tool on 32 popular projects. Version
0.6.0 reports something in 25 of them, 108 calls in all.
[The scan](https://github.com/YanpengQi7/flake8-tmo/blob/main/evidence/scan_projects.md)
lists every project, commit and report, and
[`scan_projects.py`](https://github.com/YanpengQi7/flake8-tmo/blob/main/evidence/scan_projects.py)
repeats it.

How many of the reports are wrong? Claude, an AI model, read the source of all 92
reports of version 0.4.0. No person has checked its answers. 78 were right, 6 are right
only with redis-py below 8, and 8 were wrong because the code never connects. Version
0.5.0 fixes 2 of those 8 and adds 8 reports, and 0.6.0 adds 10. Those 18 were read the same
way: 17 are right, and one is right only with redis-py below 8.
Of the 78, 56 are in product code and the others in build scripts and tests, where a hang
matters less.
[The list](https://github.com/YanpengQi7/flake8-tmo/blob/main/evidence/scan_verdicts.md)
gives a reason for each one.

## Install

```console
pip install flake8-tmo
```

Python 3.11 or newer.

## The command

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
- Tests are checked too. In the 32 projects above, 210 of the 318 reports of a run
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

### Settings and output formats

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

## With flake8, pre-commit or GitHub Actions

Once installed next to flake8, the plugin runs with your other checks:

```console
$ flake8 --select=TMO app.py
app.py:5:6: TMO202 psycopg2.connect without connect_timeout can block forever while connecting (for example, add connect_timeout=5)
app.py:9:18: TMO201 asyncpg.create_pool without command_timeout: queries can block forever (for example, add command_timeout=60)
```

As a pre-commit hook:

```yaml
repos:
  - repo: https://github.com/YanpengQi7/flake8-tmo
    rev: v0.6.0
    hooks:
      - id: flake8-tmo
        exclude: ^tests/
```

As a GitHub Action (after `actions/setup-python`):

```yaml
- uses: YanpengQi7/flake8-tmo@v0.6.0
  with:
    paths: src
```

The hook and the action also fail on a file that cannot be read or parsed, so a
wrong path or a syntax error does not look like a pass. The hook runs flake8 and
reads its configuration. The action does the same in 0.3.1; from 0.4.0 on it runs
the command, so it reads `[tool.flake8-tmo]` instead.

## Rules

| Code | Reports | Any of these is enough |
|---|---|---|
| TMO101 | `redis.Redis`, `ConnectionPool`, `RedisCluster`, `Sentinel`, `from_url` (sync and asyncio), only if your project allows redis-py < 8 | `socket_timeout` |
| TMO102 | `valkey.Valkey`, `StrictValkey`, `ValkeyCluster`, `Sentinel` (sync) | `socket_timeout` |
| TMO201 | `asyncpg.connect`, `create_pool` | `command_timeout` |
| TMO202 | `psycopg2.connect`, `psycopg2.pool` classes (covers connecting only) | `connect_timeout`, also in the DSN |
| TMO203 | `pymysql.connect`, `MySQLdb.connect`, `asyncmy.connect`, `create_pool` | `read_timeout` |
| TMO204 | `mysql.connector.connect`, `pooling.MySQLConnectionPool` (0.5.0) (covers connecting only) | `connection_timeout`, `connect_timeout` |
| TMO205 | SQLAlchemy and SQLModel `create_engine`, `create_async_engine`, for the drivers below | the driver's setting, in `connect_args` or in the URL |
| TMO206 | `pinotdb.connect`, `connect_async` (0.6.0) | `timeout` |
| TMO301 | pymongo and motor clients | `timeoutMS`, `socketTimeoutMS`, also in the URI |
| TMO302 | pymemcache clients | `timeout` |
| TMO401 | `aiohttp.ClientTimeout(...)` that drops the 300 s default | `total`, `sock_read` |
| TMO402 | urllib3: `PoolManager`, `ProxyManager`, `HTTPConnectionPool`, `Timeout(...)` without a read limit (0.4.0) | `timeout`; `total`, `read` for `Timeout` |
| TMO403 | `httplib2.Http` (0.4.0) | `timeout` |
| TMO404 | `websocket.create_connection` from websocket-client (0.4.0) | `timeout` |
| TMO405 | `influxdb.InfluxDBClient`, `DataFrameClient`, `from_dsn` (0.5.0) | `timeout` |
| TMO501 | `socket.create_connection`, `smtplib`, `ftplib`, `imaplib`, `poplib`, `http.client`, `urllib.request.urlopen`, `build_opener().open` (0.5.0), `urlretrieve` (0.5.0, see below), `xmlrpc.client.ServerProxy` (0.6.0, see below) | `timeout` |
| TMO502 | `ldap3.Connection` (0.4.0) | `receive_timeout`, or `connect_timeout` on the `Server` |
| TMO901 | off by default: the timeout is literally `None` | |
| TMO902 | off by default: the URL or DSN is not a string in this file, or a variable that may hold another one, so it cannot be checked | |

Turn on the optional codes with `--extend-select=TMO901,TMO902`, in the command
and in flake8. `TMO902` is
worth it if you want to be strict: `redis.from_url(settings.REDIS_URL)` is a
very common way to build a client, and by default it is not reported.

For psycopg2, pymongo, pinotdb and `aiohttp.ClientTimeout`, a timeout of `0` means "wait
forever", so it is reported under the rule's own code.

`ftplib.FTP()` and `smtplib.SMTP()` without a host connect later. For these the
`connect()` call is reported, if both calls are in the same function (or the
client is a plain variable) and neither sets a timeout.

`urlretrieve` has no timeout argument. Use `urlopen(url, timeout=30)` with
`shutil.copyfileobj`, or call `socket.setdefaulttimeout(30)` once in the program. A file
that calls `setdefaulttimeout` gets no `TMO402`, `TMO403` and `TMO501` reports.

`xmlrpc.client.ServerProxy` has no timeout argument either. Give it a `transport` that sets
one, or call `socket.setdefaulttimeout(30)`. A `ServerProxy` with a `transport` is not reported.

`socket.create_connection` is not reported if `settimeout()` follows in the same function,
before the first `recv()`, or if it only checks that a port is open, as in
`create_connection(address).close()`: connecting alone does end, after about two minutes
on Linux.

A `Sentinel` uses `sentinel_kwargs`, when you pass it, to look up the master. So
`Sentinel(hosts, socket_timeout=1, sentinel_kwargs={"password": p})` is reported:
that lookup has no timeout.

A urllib3 pool is not reported if a request in the same file sets a timeout, or if
it is made in the `init_poolmanager` method of a `requests` adapter. An ldap3
connection is reported only if its `Server` is made in the same file.

Silence one line with `# noqa: TMO101`, or a whole file with `# flake8: noqa` on
a line of its own. The command and the plugin treat these comments the same way.

### SQLAlchemy

SQLAlchemy has no timeout of its own here. It passes `connect_args` and the query
part of the URL on to the database driver, so `TMO205` depends on the driver:

| URL starts with | Needs |
|---|---|
| `postgresql+psycopg2://` | `connect_timeout` (covers connecting only) |
| `postgresql+asyncpg://` | `command_timeout` |
| `postgresql+pg8000://` | `timeout` |
| `mysql://`, `mysql+mysqldb://`, `mysql+pymysql://`, `mysql+asyncmy://` | `read_timeout` |
| `mysql+mysqlconnector://` | `connection_timeout` (covers connecting only) |

- `mariadb://` works like `mysql://`.
- A plain `postgresql://` means psycopg2 before SQLAlchemy 2.1 and psycopg from
  2.1 on. It is reported only if your project allows a version below 2.1, which
  is read from the same files as the redis-py version.
- Other drivers, such as SQLite, psycopg, aiomysql and pyodbc, are never reported.
- An f-string such as `f"mysql://{user}:{password}@{host}/{name}"` is checked. If
  the driver or the options cannot be seen, as in `create_engine(settings.URL)`,
  the call only shows up with `TMO902`.

### Which redis-py you use

redis-py 8.0 added a 5 second default timeout. `TMO101` reads the lowest version
your project allows from these files, next to the code or in a parent directory:

- `pyproject.toml` (standard and Poetry tables), `setup.cfg`, `Pipfile`
- `setup.py` (0.5.0), if `install_requires` or `extras_require` is written out there. The
  file is not run
- `requirements*.txt` and `requirements/*.txt`, with the files they include by `-r`
- `uv.lock` and `poetry.lock`, if the files above set no limit

What the project always installs goes first. Extras, development groups and
requirements files count only if the required dependencies set no limit.

With only an upper limit, such as `redis<8`, it uses the newest version that
fits. With no limit at all it reports nothing, but from 0.5.0 on the summary of the
command says how many calls depend on the version. You can also set the version, with
`--min-versions=redis=7.4` in the command or in the flake8 configuration:

```ini
[flake8]
tmo-min-versions = redis=7.4
```

## Known limitations

- A URL in a variable is followed only if the variable can hold nothing else: one
  assignment of a string or f-string in the same file, in the same function as the call or
  one around it, and not in a branch that the call is outside of. `self.url` is followed
  only inside the method that sets it. Other variables, such as a dict of options or a
  timeout that is `None`, are not followed, except for the late `connect()` calls above.
  Nothing is followed across files.
- A SQLAlchemy engine that never connects, for example in a unit test, is still
  reported.
- A plain `socket.socket()` and `asyncio.open_connection` are not checked. For the second,
  use `asyncio.wait_for` or `asyncio.timeout`.
- SQLAlchemy `engine_from_config` is not checked, because its URL is in a config file.
- Some database drivers can block forever but have no rule, such as PyHive, oracledb and
  teradatasql. The measurements say why.
- Calls with `*args` or `**kwargs` are skipped.
- A name that may refer to two things at the point of the call is ignored, for
  example one import in `if` and a different one in `else`.
- `if timeout is not None: f(timeout=timeout) else: f()` still reports the second call.
- It has to run on a Python new enough to parse your code. With uv you can pick
  one, for example `uvx --python 3.14 flake8-tmo .`.

## Development

```console
pip install -e . pytest
pytest
```

To release, set the version in `pyproject.toml` and publish a GitHub release with
the tag `v<version>`. The [release workflow](https://github.com/YanpengQi7/flake8-tmo/blob/main/.github/workflows/release.yml)
builds the package, tests it and uploads it to PyPI.

`docs/record_demo.py` records the demo.

## Related

All of these are about one problem: a dependency that hangs without disconnecting.

- [inference-outage-lab](https://github.com/YanpengQi7/inference-outage-lab)
  measures what users see when an LLM server hangs.
- [outage-proof](https://github.com/YanpengQi7/outage-proof) breaks the
  dependencies of a Node.js app and shows what goes down with them.
- [bowout](https://github.com/YanpengQi7/bowout) lets a Node.js service shut down
  on time when a dependency is stuck.

## License

MIT
