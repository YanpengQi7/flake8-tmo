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

As of December 29, 2026, the only fix I have proposed is
[a pull request](https://github.com/apache/airflow/pull/80116) that adds a timeout
option to Airflow's FTP hooks. It is open and not merged. I have not reported the
others yet.

All rows except Airflow come from running the tool on 32 popular projects. It
reported something in 24 of them.
[The scan](https://github.com/YanpengQi7/flake8-tmo/blob/main/evidence/scan_projects.md)
lists every project, commit and report, and
[`scan_projects.py`](https://github.com/YanpengQi7/flake8-tmo/blob/main/evidence/scan_projects.py)
repeats it. Many of the reports are in build scripts and test helpers, where a
hang matters less. The first scan also had three wrong reports in Prefect, because
the tool took the redis-py version from the development dependencies. Version 0.3.1
fixed this.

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
- It does not read a configuration file, so flake8 settings do not apply here.
- Findings go to stdout, the summary and errors to stderr.

| Exit code | Meaning |
|---|---|
| 0 | no problems found |
| 1 | problems found |
| 2 | something could not be checked: a missing path, a directory without Python files, a file that cannot be read or parsed, or a bad option |

One bad file does not stop the run. The other files are still checked, and the
exit code is 2.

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
    rev: v0.3.1
    hooks:
      - id: flake8-tmo
        exclude: ^tests/
```

As a GitHub Action (after `actions/setup-python`):

```yaml
- uses: YanpengQi7/flake8-tmo@v0.3.1
  with:
    paths: src
```

The hook and the action also fail on a file that flake8 cannot read or parse
(`E9` codes), so a wrong path or a syntax error does not look like a pass.

## Rules

| Code | Reports | Any of these is enough |
|---|---|---|
| TMO101 | `redis.Redis`, `ConnectionPool`, `RedisCluster`, `Sentinel`, `from_url` (sync and asyncio), only if your project allows redis-py < 8 | `socket_timeout` |
| TMO102 | `valkey.Valkey`, `StrictValkey`, `ValkeyCluster`, `Sentinel` (sync) | `socket_timeout` |
| TMO201 | `asyncpg.connect`, `create_pool` | `command_timeout` |
| TMO202 | `psycopg2.connect`, `psycopg2.pool` classes (covers connecting only) | `connect_timeout`, also in the DSN |
| TMO203 | `pymysql.connect`, `MySQLdb.connect`, `asyncmy.connect`, `create_pool` | `read_timeout` |
| TMO204 | `mysql.connector.connect` (covers connecting only) | `connection_timeout`, `connect_timeout` |
| TMO205 | SQLAlchemy and SQLModel `create_engine`, `create_async_engine`, for the drivers below | the driver's setting, in `connect_args` or in the URL |
| TMO301 | pymongo and motor clients | `timeoutMS`, `socketTimeoutMS`, also in the URI |
| TMO302 | pymemcache clients | `timeout` |
| TMO401 | `aiohttp.ClientTimeout(...)` that drops the 300 s default | `total`, `sock_read` |
| TMO501 | `socket.create_connection`, `smtplib`, `ftplib`, `imaplib`, `poplib`, `http.client`, `urllib.request.urlopen` | `timeout` |
| TMO901 | off by default: the timeout is literally `None` | |
| TMO902 | off by default: the URL or DSN is not a literal, so it cannot be checked | |

Turn on the optional codes with `--extend-select=TMO901,TMO902`, in the command
and in flake8. `TMO902` is
worth it if you want to be strict: `redis.from_url(settings.REDIS_URL)` is a
very common way to build a client, and by default it is not reported.

For psycopg2, pymongo and `aiohttp.ClientTimeout`, a timeout of `0` means "wait
forever", so it is reported under the rule's own code.

`ftplib.FTP()` and `smtplib.SMTP()` without a host connect later. For these the
`connect()` call is reported, if both calls are in the same function (or the
client is a plain variable) and neither sets a timeout.

A `Sentinel` uses `sentinel_kwargs`, when you pass it, to look up the master. So
`Sentinel(hosts, socket_timeout=1, sentinel_kwargs={"password": p})` is reported:
that lookup has no timeout.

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
- `requirements*.txt` and `requirements/*.txt`, with the files they include by `-r`
- `uv.lock` and `poetry.lock`, if the files above set no limit

What the project always installs goes first. Extras, development groups and
requirements files count only if the required dependencies set no limit.

With only an upper limit, such as `redis<8`, it uses the newest version that
fits. With no limit at all it stays quiet. You can also set the version, with
`--min-versions=redis=7.4` in the command or in the flake8 configuration:

```ini
[flake8]
tmo-min-versions = redis=7.4
```

## Measurements

Python 3.13 on macOS (arm64), December 2026. "Blocked" means the call had not
returned when the script gave up.

Against a server that accepts the connection and never answers (65 s limit),
from [`run_silent.py`](https://github.com/YanpengQi7/flake8-tmo/blob/main/evidence/run_silent.py):

| Client | Without a timeout | With one |
|---|---|---|
| redis-py 7.4.1 | blocked | `socket_timeout=2`: error after 17 s |
| redis-py 8.2.1 (5 s default) | error after 60 s | `socket_timeout=2`: error after 26 s |
| valkey 6.2.0, sync | blocked | not measured |
| redis-py 7.4.1, `RedisCluster` | blocked | `socket_timeout=2`: error after 3 s |
| redis-py 7.4.1, `Sentinel.discover_master` | blocked | `socket_timeout=2`: error after 15 s |
| psycopg2 2.9.13 | blocked | `connect_timeout=3`: 3 s |
| PyMySQL 1.2.4 | blocked | `read_timeout=3`: 3 s |
| mysql-connector 26.10.0 | blocked | `connection_timeout=3`: 4 s |
| pymemcache 4.0.0 | blocked | `timeout=2`: 2 s |
| aiohttp 3.14.5, `ClientTimeout(connect=2)` | blocked | `ClientTimeout(sock_read=2)`: 2 s |
| `smtplib`, `ftplib`, `imaplib`, `http.client`, `socket` | blocked | not measured |

The `RedisCluster` and `Sentinel` rows were measured on Linux. In the same run
these were still blocked after 65 s: psycopg2 with `connect_timeout=0`,
`psycopg2.pool.SimpleConnectionPool` without a timeout,
`aiohttp.ClientTimeout(total=0)`, and `Sentinel` with a `sentinel_kwargs` that
has no `socket_timeout`. With redis-py 8.2.1, `RedisCluster` and `Sentinel`
gave an error after 6 s.

Against a server that is frozen with SIGSTOP after the client connected (48 s
limit), from [`run_frozen.py`](https://github.com/YanpengQi7/flake8-tmo/blob/main/evidence/run_frozen.py). PostgreSQL 16.2 and
Redis 7.4.1 are real servers; MongoDB is a small fake that only answers `hello`.

| Client | Without a timeout | With one |
|---|---|---|
| asyncpg 0.32.0 | blocked | `command_timeout=3`: 3 s |
| redis-py 7.4.1 | blocked | `socket_timeout=2`: error after 18 s |
| pymongo 4.20.3 | blocked | `timeoutMS=3000`: 3 s, `socketTimeoutMS=3000`: 14 s |

pymongo with `timeoutMS=0` or `socketTimeoutMS=0` was also blocked (on Linux).

pymongo is a special case. When the whole server is frozen, its background check
notices that in the end: without a timeout, a call gave an error after 27 to 58 s
on Linux. When the server still answered that check but not the query, the call was
still blocked after 270 s.

### Measured for 0.3.0

Python 3.13 on Linux (x86-64), December 2026, with the same scripts. PostgreSQL
16 and MariaDB 10.11 are real servers. "Silent" is a server that accepts the
connection and never answers (65 s limit). "Frozen" is a server that was stopped
with SIGSTOP after the client connected (48 s limit).

| Client | Silent | Frozen |
|---|---|---|
| mysqlclient 2.3.2 (`MySQLdb`, with MariaDB's C library) | blocked | blocked |
| with `connect_timeout=3` | 3 s | blocked |
| with `read_timeout=3` | blocked | 3 s |
| PyMySQL 1.2.4 | blocked | blocked |
| with `read_timeout=3` | 3 s | 3 s |
| asyncmy 0.3.0 | blocked | blocked |
| with `read_timeout=3` | 3 s | 3 s |
| mysql-connector 26.10.0 | blocked | blocked |
| with `connection_timeout=3` | 4 s | blocked |
| pg8000 1.31.8 | blocked | blocked |
| with `timeout=3` | 3 s | 3 s |
| valkey 6.2.0 `ValkeyCluster`, `Sentinel` | blocked | not measured |
| with `socket_timeout=2` | 2 s | not measured |
| `urllib.request.urlopen` | blocked | not measured |
| with `timeout=2` | 2 s | not measured |
| `ftplib.FTP().connect()`, `smtplib.SMTP().connect()` | blocked | not measured |
| with `timeout=2` | 2 s | not measured |

SQLAlchemy 2.1.10 gave the same results as the drivers above, with the timeout in
`connect_args`. With psycopg2 and `connect_timeout=3` it was 3 s for a silent
server and blocked for a frozen one. With asyncpg and `command_timeout=3` it was
5 s for a frozen one.

There is no rule for these:

- **psycopg 3.3.11:** gives up connecting after 130 s by default.
- **paramiko 5.1.0:** `SSHClient.connect` gave an error after about 15 s.
- **aiomysql 0.3.2:** blocked, also with `connect_timeout=3`, and it has no read
  timeout. `asyncio.timeout()` around the call does work.
- **valkey:** `from_url`, connection pools and `valkey.asyncio` have a 5 s default.

Things to know:

- **Retries multiply timeouts.** redis-py retries, so the real wait is several
  times the number you set.
- **psycopg has no good setting for a frozen server.** With PostgreSQL frozen,
  `connect_timeout`, `statement_timeout`, `tcp_user_timeout` and keepalives did
  not make the query return. `TMO202` only protects the connect step.
- **mysqlclient needs both settings.** `connect_timeout` covers connecting and
  `read_timeout` covers queries. `TMO203` only checks `read_timeout`.
- **mysql-connector has a separate `read_timeout` for queries** (3 s with
  `read_timeout=3` and a frozen server). `TMO204` only checks the connect step.

## Other tools

Use ruff's `S113` or bandit's `B113` for `requests` and `httpx`; this tool does
not repeat them. `flake8-timeout` checks calls for an argument named `timeout`;
this tool knows each library's own parameter names and defaults.

## Known limitations

- Variables are not followed, except for the late `connect()` calls above, and
  nothing is followed across files.
- A SQLAlchemy engine that never connects, for example in a unit test, is still
  reported.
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

The measurement scripts need the client libraries installed. `run_frozen.py`
also needs a PostgreSQL `bin` directory and the `redis-server`,
`mariadb-install-db` and `mariadbd` binaries. `docs/record_demo.py` records the
demo.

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
