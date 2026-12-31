# flake8-tmo

Finds Python database, Redis and network clients created without a timeout, where the
library's default is to wait forever.

A server that refuses connections gives you an error at once. A server that hangs without
closing the socket (a frozen process, a proxy that lost its backend) gives you nothing, and
a client with no timeout waits for as long as that lasts.

![A program hangs, flake8-tmo finds the line, and a timeout fixes it](https://raw.githubusercontent.com/YanpengQi7/flake8-tmo/main/docs/demo.gif)

## Try it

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

That needs [uv](https://docs.astral.sh/uv/) and nothing else: no
configuration, and it does not matter which linter the project uses. Or use
`pip install flake8-tmo` (Python 3.11 or newer). It only reads the syntax tree and never
imports or runs your code.

## Why not the linter you have?

I ran the current versions on one file, with every call missing its timeout:

| Call | ruff `S113`, bandit `B113`, pylint | flake8-timeout | precli | flake8-tmo |
|---|---|---|---|---|
| `requests.get` | yes | yes | no | no, use one of the others |
| `urllib.request.urlopen` | no | yes | no | yes |
| `smtplib`, `ftplib`, `imaplib`, `poplib`, `socket.create_connection` | no | no | yes | yes |
| `http.client`, `httplib2`, `urllib3.PoolManager` | no | no | no | yes |
| `redis`, `psycopg2`, `asyncpg`, `pymongo`, `pymysql` | no | no | no | yes |
| SQLAlchemy `create_engine` | no | no | no | yes |

[Versions, the file and the commands](https://github.com/YanpengQi7/flake8-tmo/blob/main/docs/comparison.md)

Database clients name their timeouts differently (`connect_timeout`, `command_timeout`,
`socketTimeoutMS`), some accept them in the URL, and some versions have a safe default. This
tool knows these differences. Every rule is based on
[a measurement](https://github.com/YanpengQi7/flake8-tmo/blob/main/docs/measurements.md)
of the client against a server that stopped answering.

## With flake8, pre-commit or GitHub Actions

**flake8:** install it next to flake8, and it runs with your other checks. To see only its
reports, use `flake8 --select=TMO`.

**pre-commit:**

```yaml
repos:
  - repo: https://github.com/YanpengQi7/flake8-tmo
    rev: v0.6.1
    hooks:
      - id: flake8-tmo
        exclude: ^tests/
```

**GitHub Actions**, after `actions/setup-python`:

```yaml
- uses: YanpengQi7/flake8-tmo@v0.6.1
  with:
    paths: src
```

The command can also write
[SARIF for GitHub code scanning](https://github.com/YanpengQi7/flake8-tmo/blob/main/docs/command.md#settings-and-output-formats).

## Silence a report

- One line: `# noqa: TMO202`
- A whole file: `# flake8: noqa` on a line of its own
- A code or a directory, for the command and the GitHub Action, in `pyproject.toml`:

```toml
[tool.flake8-tmo]
exclude = ["tests", "*_pb2.py"]
ignore = ["TMO501"]
```

flake8 and the pre-commit hook read the flake8 configuration instead.

## Rules

| Codes | Clients |
|---|---|
| TMO101, TMO102 | redis-py (only if your project allows a version below 8), valkey |
| TMO201 to TMO206 | asyncpg, psycopg2, PyMySQL, mysqlclient, asyncmy, mysql-connector, SQLAlchemy, pinotdb |
| TMO301, TMO302 | pymongo and motor, pymemcache |
| TMO401 to TMO405 | aiohttp `ClientTimeout`, urllib3, httplib2, websocket-client, influxdb |
| TMO501, TMO502 | standard library (`socket`, `smtplib`, `ftplib`, `imaplib`, `poplib`, `http.client`, `urllib.request`, `xmlrpc.client`), ldap3 |
| TMO901, TMO902 | off by default: the timeout is `None`, or the URL cannot be checked |

[What each code reports, and which argument fixes it](https://github.com/YanpengQi7/flake8-tmo/blob/main/docs/rules.md)

By default, `redis.from_url(settings.REDIS_URL)` is not reported, because the URL may set a
timeout. `--extend-select=TMO902` shows such calls.

## How accurate is it?

Version 0.6.0 reports 108 calls in 25 of 32 popular projects, with directories
such as `tests` and `examples` left out. **Claude, an AI model, read the source of each one. No person has checked its answers:**

- 95 are right: nothing visible in the project limits the wait. 69 of them are in product
  code, the others in build scripts and tests.
- 7 are right only with redis-py below 8.
- 6 are wrong, because the code never connects.

"Right" does not say how likely a hang is. I ran the code behind some reports, in Dagster,
Feast, Great Expectations, Prefect and LlamaIndex, against a server that stops answering:
every call was still waiting after 2 minutes.
[The projects, the lines and how to repeat it](https://github.com/YanpengQi7/flake8-tmo/blob/main/docs/real-projects.md)

It also misses calls, for example those with `**kwargs` or with a URL from another file.

## More

- [The command](https://github.com/YanpengQi7/flake8-tmo/blob/main/docs/command.md):
  options, settings, exit codes, output formats
- [Known limitations](https://github.com/YanpengQi7/flake8-tmo/blob/main/docs/rules.md#known-limitations)
- [SQLAlchemy](https://github.com/YanpengQi7/flake8-tmo/blob/main/docs/rules.md#sqlalchemy)
  and [which redis-py you use](https://github.com/YanpengQi7/flake8-tmo/blob/main/docs/rules.md#which-redis-py-you-use)
- [Changelog](https://github.com/YanpengQi7/flake8-tmo/blob/main/CHANGELOG.md) and
  [development](https://github.com/YanpengQi7/flake8-tmo/blob/main/docs/development.md)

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
