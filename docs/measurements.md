# Measurements

What each client does when the server stops answering, with and without a timeout.
The rules of flake8-tmo are based on these runs.

Python 3.13 on macOS (arm64), December 2026. "Blocked" means the call had not
returned when the script gave up.

Against a server that accepts the connection and never answers (65 s limit),
from [`run_silent.py`](../evidence/run_silent.py):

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
limit), from [`run_frozen.py`](../evidence/run_frozen.py). PostgreSQL 16.2 and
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

## Measured for 0.3.0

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

## Measured for 0.4.0

Python 3.13 on macOS (arm64), December 29, 2026, with `run_silent.py` and a silent
server (65 s limit).

| Client | Without a timeout | With one |
|---|---|---|
| urllib3 2.8.1, `PoolManager`, `HTTPConnectionPool` | blocked | `timeout=2`: 2 s (without retries) |
| urllib3 2.8.1, `Timeout(connect=2)` | blocked | `Timeout(total=2)`: 2 s |
| websocket-client 1.9.2, `create_connection` | blocked | `timeout=2`: 2 s |
| httplib2 0.32.1 | blocked | `timeout=2`: 2 s |
| ldap3 2.9.1, `Connection.bind` | blocked | `receive_timeout=2`: 2 s, or `connect_timeout=2` on the `Server`: 2 s |

There is no rule for these:

- **urllib3:** `urllib3.request()` has a default of 3 s. With its retries it gave an
  error after 12 s.
- **pymssql 2.6.0:** blocked, also with `timeout=2`. With `login_timeout=2` it gave an
  error after 10 s. The query timeout was not measured, because that needs a real
  SQL Server.
- **clickhouse-driver 0.2.11:** still waiting after 65 s with the defaults. It has a
  limit of 300 s in its code. No setting was measured.
- **neo4j 6.4.1 and docker 7.2.0:** error after 60 s. **pika 1.5.2:** 15 s.
  **kafka-python-ng 2.2.3:** 2 s.

## Measured for 0.5.0

Python 3.13 on macOS (arm64), December 30, 2026, with `run_silent.py` and a silent
server (65 s limit).

| Client | Without a timeout | With one |
|---|---|---|
| influxdb 5.3.2, `InfluxDBClient`, `DataFrameClient`, `from_dsn` | blocked | `timeout=2`: error after 10 s |
| the same with `timeout=2, retries=0` | | blocked, because 0 means that it retries forever |
| kubernetes 37.0.3, `list_namespace` | blocked | `_request_timeout=2`: error after 9 s |
| the same with `timeout_seconds=2`, which only the server uses | | blocked |
| oracledb 26.2.0, `connect` | blocked | `tcp_connect_timeout=2`: blocked |

There is a rule for influxdb, but not for the other two:

- **oracledb:** no setting that I tried ends a connect to a silent server: not
  `tcp_connect_timeout`, `retry_count`, `expire_time` or `socket.setdefaulttimeout`,
  and not `wait_timeout` for a pool. `asyncio.timeout()` around `connect_async` does
  work. `call_timeout` is set after connecting and was not measured.
- **kubernetes:** the setting belongs to each call and not to the client. In the 32
  scanned projects the tool can tell for only 40 of 186 such calls that they belong to
  this library, and 39 of those 40 have no `_request_timeout`. A rule would miss most
  calls and still add 39 reports.

Python 3.13 on Linux (x86-64), December 31, 2026, with `LIMIT=180 python run_silent.py`:

| Call | Result |
|---|---|
| `socket.create_connection`, then `settimeout(2)` and `recv` | error after 2 s |
| `http.client.HTTPConnection`, then `timeout = 2` on the object | error after 2 s |
| `httplib2.Http`, then `timeout = 2` on the object | error after 2 s |
| `socket.create_connection` to a server that does not even accept | error after 135 s, from Linux itself |
| `urllib.request.urlretrieve`, `build_opener().open` | still blocked after 180 s |
| `urlretrieve` after `socket.setdefaulttimeout(2)`, `build_opener().open` with `timeout=2` | error after 2 s |
| mysql-connector 26.10.0, `MySQLConnectionPool` | still blocked after 180 s |
| the same with `connection_timeout=3` | error after 3 s |

So sockets, `HTTPConnection` and `Http` are not reported when the timeout is set after the
call, and neither is a `create_connection` whose socket is never read.

## Measured after 0.5.1

Python 3.13 on Linux (x86-64), December 31, 2026, with `run_silent.py` and a silent server.
"Blocked" is after 65 s, or after 280 s where it says so.

| Client | Without a timeout | With one |
|---|---|---|
| pinotdb 10.0.3, `connect` | blocked (280 s) | `timeout=2`: error after 2 s |
| the same with `timeout=0` | | blocked |
| pinotdb 10.0.3, `connect_async` | blocked | `timeout=2`: error after 2 s |
| `xmlrpc.client.ServerProxy` | blocked | `socket.setdefaulttimeout(2)`, or a `transport` that sets 2 s: error after 2 s |

There is no rule for these:

- **PyHive 0.7.0:** blocked (280 s), also after `socket.setdefaulttimeout(2)`. `connect` has no
  timeout argument. A `thrift_transport` with `setTimeout(2000)` gave an error after 2 s, but
  then you have to build the login (SASL) part yourself.
- **teradatasql 20.0.0.76:** blocked (280 s), also with `connect_timeout="2000"`.
- **vertica-python 1.4.0, redshift-connector 2.2.1, impyla 0.24.0:** blocked. With
  `connection_timeout=2`, `timeout=2` and `timeout=2` they gave an error after 2, 3 and 7 s.
  In the product code of the scanned projects these calls all use `**kwargs`, so a rule would
  report none of them.
- **ibm_db 3.4.0:** blocked. With `ConnectTimeout=2` in the connection string it gave an error
  after 2 s. Only the connect step was measured.
- **`asyncio.open_connection`, then `read`:** blocked. `asyncio.wait_for` does work.
- **trino 0.341.0 and presto-python-client 0.8.4:** error after 90 s, three tries of 30 s.
- **aiosmtplib 6.0.0:** 60 s. **influxdb-client 1.50.0 (InfluxDB 2.x):** 11 s.
  **pyexasol 4.2.0:** 11 s. **intersystems-irispython 5.4.3:** 5 s.

## Things to know

- **Retries multiply timeouts.** redis-py and urllib3 retry, so the real wait is
  several times the number you set.
- **psycopg has no good setting for a frozen server.** With PostgreSQL frozen,
  `connect_timeout`, `statement_timeout`, `tcp_user_timeout` and keepalives did
  not make the query return. `TMO202` only protects the connect step.
- **mysqlclient needs both settings.** `connect_timeout` covers connecting and
  `read_timeout` covers queries. `TMO203` only checks `read_timeout`.
- **mysql-connector has a separate `read_timeout` for queries** (3 s with
  `read_timeout=3` and a frozen server). `TMO204` only checks the connect step.

## Run them again

The scripts need the client libraries installed. `run_frozen.py` also needs a
PostgreSQL `bin` directory and the `redis-server`, `mariadb-install-db` and
`mariadbd` binaries. `run_silent.py --only redis,urllib3` runs only the cases whose
name starts with one of these.
