# Rules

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

## SQLAlchemy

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

## Which redis-py you use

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
  teradatasql. [The measurements](measurements.md) say why.
- Calls with `*args` or `**kwargs` are skipped.
- A name that may refer to two things at the point of the call is ignored, for
  example one import in `if` and a different one in `else`.
- `if timeout is not None: f(timeout=timeout) else: f()` still reports the second call.
- It has to run on a Python new enough to parse your code. With uv you can pick
  one, for example `uvx --python 3.14 flake8-tmo .`.
