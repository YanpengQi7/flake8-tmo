# flake8-tmo

Finds database, Redis and network clients created without a timeout, where the
library's default is to wait forever. Run it as a command on any project, or as
a flake8 plugin.

```python
# app.py
import asyncpg
import psycopg2

db = psycopg2.connect(host="db.internal", dbname="app")


async def main():
    pool = await asyncpg.create_pool("postgresql://db.internal/app")
```

```console
$ uvx --from git+https://github.com/YanpengQi7/flake8-tmo flake8-tmo .
app.py:5:6: TMO202 psycopg2.connect without connect_timeout can block forever while connecting
app.py:9:18: TMO201 asyncpg.create_pool without command_timeout: queries can block forever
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

I ran into this in [saq](https://github.com/tobymao/saq/pull/337): with Redis
frozen, a worker that got SIGTERM was still running 30 seconds later.

This tool would **not** have reported that code with its default rules. saq
builds its client from a URL, and the timeout could be inside the URL, so the
call only shows up with `TMO902` turned on. The saq change also fixes a shutdown
path, not a missing timeout. It is why I wrote this, not something the tool
catches.

## Install

```console
pip install git+https://github.com/YanpengQi7/flake8-tmo
```

Python 3.11 or newer. It is not on PyPI yet.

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
app.py:5:6: TMO202 psycopg2.connect without connect_timeout can block forever while connecting
app.py:9:18: TMO201 asyncpg.create_pool without command_timeout: queries can block forever
```

As a pre-commit hook:

```yaml
repos:
  - repo: https://github.com/YanpengQi7/flake8-tmo
    rev: e33589814c56951961218bcaf91d7f2994691d20  # 0.1.1
    hooks:
      - id: flake8-tmo
        exclude: ^tests/
```

As a GitHub Action (after `actions/setup-python`):

```yaml
- uses: YanpengQi7/flake8-tmo@e33589814c56951961218bcaf91d7f2994691d20  # 0.1.1
  with:
    paths: src
```

The hook and the action also fail on a file that flake8 cannot read or parse
(`E9` codes), so a wrong path or a syntax error does not look like a pass.

## Rules

| Code | Reports | Any of these is enough |
|---|---|---|
| TMO101 | `redis.Redis`, `ConnectionPool`, `RedisCluster`, `Sentinel`, `from_url` (sync and asyncio), only if your project allows redis-py < 8 | `socket_timeout` |
| TMO102 | `valkey.Valkey`, `StrictValkey` (sync) | `socket_timeout` |
| TMO201 | `asyncpg.connect`, `create_pool` | `command_timeout` |
| TMO202 | `psycopg2.connect`, `psycopg2.pool` classes (covers connecting only) | `connect_timeout`, also in the DSN |
| TMO203 | `pymysql.connect` | `read_timeout` |
| TMO204 | `mysql.connector.connect` | `connection_timeout`, `connect_timeout` |
| TMO301 | pymongo and motor clients | `timeoutMS`, `socketTimeoutMS`, also in the URI |
| TMO302 | pymemcache clients | `timeout` |
| TMO401 | `aiohttp.ClientTimeout(...)` that drops the 300 s default | `total`, `sock_read` |
| TMO501 | `socket.create_connection`, `smtplib`, `ftplib`, `imaplib`, `poplib`, `http.client` | `timeout` |
| TMO901 | off by default: the timeout is literally `None` | |
| TMO902 | off by default: the URL or DSN is not a literal, so it cannot be checked | |

Turn on the optional codes with `--extend-select=TMO901,TMO902`, in the command
and in flake8. `TMO902` is
worth it if you want to be strict: `redis.from_url(settings.REDIS_URL)` is a
very common way to build a client, and by default it is not reported.

For psycopg2, pymongo and `aiohttp.ClientTimeout`, a timeout of `0` means "wait
forever", so it is reported under the rule's own code.

A `Sentinel` uses `sentinel_kwargs`, when you pass it, to look up the master. So
`Sentinel(hosts, socket_timeout=1, sentinel_kwargs={"password": p})` is reported:
that lookup has no timeout.

Silence one line with `# noqa: TMO101`, or a whole file with `# flake8: noqa` on
a line of its own. The command and the plugin treat these comments the same way.

### Which redis-py you use

redis-py 8.0 added a 5 second default timeout. `TMO101` reads the lowest version
your project allows from these files, next to the code or in a parent directory:

- `pyproject.toml` (standard and Poetry tables), `setup.cfg`, `Pipfile`
- `requirements*.txt` and `requirements/*.txt`, with the files they include by `-r`
- `uv.lock` and `poetry.lock`, if the files above set no limit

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

Two things to know:

- **Retries multiply timeouts.** redis-py retries, so the real wait is several
  times the number you set.
- **psycopg has no good setting for a frozen server.** With PostgreSQL frozen,
  `connect_timeout`, `statement_timeout`, `tcp_user_timeout` and keepalives did
  not make the query return. `TMO202` only protects the connect step.

## Other tools

Use ruff's `S113` or bandit's `B113` for `requests` and `httpx`; this tool does
not repeat them. `flake8-timeout` checks calls for an argument named `timeout`;
this tool knows each library's own parameter names and defaults.

## Known limitations

- Variables are not followed, and nothing is followed across files.
- Calls with `*args` or `**kwargs` are skipped.
- A name that may refer to two things at the point of the call is ignored, for
  example one import in `if` and a different one in `else`.
- `if timeout is not None: f(timeout=timeout) else: f()` still reports the second call.
- It has to run on a Python new enough to parse your code. With uv you can pick
  one, for example `uvx --python 3.14 --from ...`.

## Development

```console
pip install -e . pytest
pytest
```

To release, set the version in `pyproject.toml` and publish a GitHub release with
the tag `v<version>`. The [release workflow](https://github.com/YanpengQi7/flake8-tmo/blob/main/.github/workflows/release.yml)
builds the package, tests it and uploads it to PyPI.

The measurement scripts need the client libraries installed. `run_frozen.py`
also needs a PostgreSQL `bin` directory and a `redis-server` binary.

## License

MIT
