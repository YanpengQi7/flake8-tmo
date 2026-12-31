from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Rule:
    code: str
    message: str                      # {call} is filled in with the resolved name
    hint: str                         # an argument that fixes it
    targets: frozenset[str]           # canonical dotted names
    any_of: frozenset[str]            # one of these keywords is enough
    positional: tuple[tuple[str, int], ...] = ()  # (target, 0-based index)
    skip_if: frozenset[str] = frozenset()         # keywords that hide the config
    url_args: tuple[str, ...] = ()    # keyword names that may hold a URL/DSN
    url_position: int | None = None   # positional index of that URL/DSN
    lazy: frozenset[str] = frozenset()  # without a host, these do not connect yet
    fixed_in: tuple[str, tuple[int, ...]] | None = None
    zero_is_forever: bool = False     # the library reads 0 as "no timeout"
    nested: tuple[str, int | None] | None = None  # (keyword, index) of a dict used instead of the keywords
    nested_message: str = ""
    nested_hint: str = ""


def _names(prefixes: str, attrs: str) -> frozenset[str]:
    return frozenset(f"{p}.{a}" for p in prefixes.split() for a in attrs.split())


REDIS_SYNC = _names("redis redis.client", "Redis StrictRedis")
REDIS_ASYNC = _names("redis.asyncio redis.asyncio.client", "Redis StrictRedis")
REDIS_URL = frozenset(f"{n}.from_url" for n in REDIS_SYNC | REDIS_ASYNC) | {
    "redis.from_url", "redis.asyncio.from_url",
}
REDIS_POOL = _names(
    "redis redis.connection redis.asyncio redis.asyncio.connection",
    "ConnectionPool BlockingConnectionPool",
)
REDIS_CLUSTER = _names("redis redis.cluster redis.asyncio redis.asyncio.cluster", "RedisCluster")
# urllib3.request() has a default of 3 s, these have none
URLLIB3_POOLS = _names(
    "urllib3 urllib3.poolmanager", "PoolManager ProxyManager proxy_from_url"
) | _names("urllib3 urllib3.connectionpool", "HTTPConnectionPool HTTPSConnectionPool connection_from_url")
INFLUXDB = _names("influxdb influxdb.client", "InfluxDBClient") | _names(
    "influxdb influxdb.dataframe_client", "DataFrameClient"
)

RULES: tuple[Rule, ...] = (
    Rule(
        "TMO101", "{call} without socket_timeout can block forever (redis-py < 8)",
        "socket_timeout=5",
        REDIS_SYNC | REDIS_ASYNC | REDIS_POOL,
        frozenset({"socket_timeout"}),
        positional=tuple((n, 4) for n in sorted(REDIS_SYNC | REDIS_ASYNC)),
        skip_if=frozenset({"connection_pool"}),
        fixed_in=("redis", (8, 0)),
    ),
    Rule(
        "TMO101", "{call} without socket_timeout can block forever (redis-py < 8)",
        "socket_timeout=5",
        REDIS_URL | frozenset(f"{n}.from_url" for n in REDIS_POOL | REDIS_CLUSTER),
        frozenset({"socket_timeout"}),
        url_args=("url",), url_position=0,
        fixed_in=("redis", (8, 0)),
    ),
    Rule(
        "TMO101", "{call} without socket_timeout can block forever (redis-py < 8)",
        "socket_timeout=5",
        REDIS_CLUSTER,
        frozenset({"socket_timeout"}),
        url_args=("url",),
        fixed_in=("redis", (8, 0)),
    ),
    Rule(
        "TMO101", "{call} without socket_timeout can block forever (redis-py < 8)",
        "socket_timeout=5",
        _names("redis redis.sentinel redis.asyncio redis.asyncio.sentinel", "Sentinel"),
        frozenset({"socket_timeout"}),
        fixed_in=("redis", (8, 0)),
        nested=("sentinel_kwargs", 2),
        nested_message="{call}: sentinel_kwargs without socket_timeout can block forever (redis-py < 8)",
        nested_hint='"socket_timeout": 5 to sentinel_kwargs',
    ),
    Rule(
        "TMO102", "{call} without socket_timeout can block forever",
        "socket_timeout=5",
        _names("valkey valkey.client", "Valkey StrictValkey"),
        frozenset({"socket_timeout"}),
        positional=tuple((n, 4) for n in sorted(_names("valkey valkey.client", "Valkey StrictValkey"))),
        skip_if=frozenset({"connection_pool"}),
    ),
    # valkey.from_url, connection pools and valkey.asyncio have a 5 s default
    Rule(
        "TMO102", "{call} without socket_timeout can block forever",
        "socket_timeout=5",
        _names("valkey valkey.cluster", "ValkeyCluster"),
        frozenset({"socket_timeout"}),
        url_args=("url",),
    ),
    Rule(
        "TMO102", "{call} without socket_timeout can block forever",
        "socket_timeout=5",
        _names("valkey valkey.sentinel", "Sentinel"),
        frozenset({"socket_timeout"}),
        nested=("sentinel_kwargs", 2),
        nested_message="{call}: sentinel_kwargs without socket_timeout can block forever",
        nested_hint='"socket_timeout": 5 to sentinel_kwargs',
    ),
    Rule(
        "TMO201", "{call} without command_timeout: queries can block forever",
        "command_timeout=60",
        frozenset({"asyncpg.connect", "asyncpg.create_pool"}),
        frozenset({"command_timeout"}),
    ),
    Rule(
        "TMO202", "{call} without connect_timeout can block forever while connecting",
        "connect_timeout=5",
        frozenset({"psycopg2.connect"}),
        frozenset({"connect_timeout"}),
        # libpq ignores connect_timeout with async, and a service file can set it
        skip_if=frozenset({"async_", "async", "service"}),
        url_args=("dsn",), url_position=0,
        zero_is_forever=True,
    ),
    Rule(
        "TMO202", "{call} without connect_timeout can block forever while connecting",
        "connect_timeout=5",
        _names("psycopg2.pool", "SimpleConnectionPool ThreadedConnectionPool"),
        frozenset({"connect_timeout"}),
        skip_if=frozenset({"async_", "async", "service"}),
        url_args=("dsn",), url_position=2,  # after minconn and maxconn
        zero_is_forever=True,
    ),
    Rule(
        "TMO203", "{call} without read_timeout can block forever",
        "read_timeout=30",
        frozenset({"pymysql.connect", "pymysql.Connect", "pymysql.connections.Connection"}),
        frozenset({"read_timeout"}),
    ),
    Rule(
        "TMO203", "{call} without read_timeout can block forever",
        "connect_timeout=5, read_timeout=30",  # each covers only its own phase
        _names("MySQLdb", "connect Connect Connection") | {"MySQLdb.connections.Connection"},
        frozenset({"read_timeout"}),
        skip_if=frozenset({"read_default_file", "read_default_group"}),
    ),
    Rule(
        "TMO203", "{call} without read_timeout can block forever",
        "read_timeout=30",
        frozenset({"asyncmy.connect", "asyncmy.create_pool"}),
        frozenset({"read_timeout"}),
    ),
    Rule(
        "TMO204", "{call} without connection_timeout can block forever while connecting",
        "connection_timeout=5",
        frozenset({"mysql.connector.connect", "mysql.connector.pooling.MySQLConnectionPool"}),
        frozenset({"connection_timeout", "connect_timeout"}),
        skip_if=frozenset({"option_files"}),
    ),
    Rule(
        "TMO206", "{call} without timeout: queries can block forever",
        "timeout=30",
        _names("pinotdb pinotdb.db", "connect connect_async"),
        frozenset({"timeout"}),
        skip_if=frozenset({"session"}),  # an httpx client with its own timeout
        zero_is_forever=True,
    ),
    Rule(
        "TMO301", "{call} without timeoutMS or socketTimeoutMS: operations can block forever",
        "timeoutMS=30000",
        frozenset({
            "pymongo.MongoClient", "pymongo.AsyncMongoClient", "pymongo.mongo_client.MongoClient",
            "motor.motor_asyncio.AsyncIOMotorClient", "motor.motor_tornado.MotorClient",
        }),
        frozenset({"timeoutMS", "socketTimeoutMS"}),
        url_args=("host",), url_position=0,
        zero_is_forever=True,
    ),
    Rule(
        "TMO302", "{call} without timeout can block forever",
        "timeout=5",
        _names("pymemcache pymemcache.client pymemcache.client.base", "Client PooledClient")
        | _names("pymemcache pymemcache.client.hash", "HashClient"),
        frozenset({"timeout"}),
        positional=(
            *((n, 5) for n in sorted(_names("pymemcache pymemcache.client pymemcache.client.base", "Client PooledClient"))),
            *((n, 6) for n in sorted(_names("pymemcache pymemcache.client.hash", "HashClient"))),
        ),
    ),
    Rule(
        "TMO401", "{call} without total or sock_read removes aiohttp's 300 s default",
        "total=60",
        frozenset({"aiohttp.ClientTimeout", "aiohttp.client.ClientTimeout"}),
        frozenset({"total", "sock_read"}),
        positional=tuple(
            (n, i) for n in ("aiohttp.ClientTimeout", "aiohttp.client.ClientTimeout") for i in (0, 2)
        ),
        zero_is_forever=True,
    ),
    Rule(
        "TMO402", "{call} without timeout: requests can block forever",
        "timeout=30",
        URLLIB3_POOLS,
        frozenset({"timeout"}),
        positional=tuple((n, 2) for n in sorted(URLLIB3_POOLS) if n.endswith("ConnectionPool")),
    ),
    Rule(
        "TMO402", "{call} without total or read has no limit on waiting for the answer",
        "total=30",
        _names("urllib3 urllib3.util urllib3.util.timeout", "Timeout"),
        frozenset({"total", "read"}),
        positional=tuple(
            (f"{m}.Timeout", i) for m in ("urllib3", "urllib3.util", "urllib3.util.timeout") for i in (0, 2)
        ),
    ),
    Rule(
        "TMO403", "{call} without timeout: requests can block forever",
        "timeout=30",
        frozenset({"httplib2.Http"}),
        frozenset({"timeout"}),
        positional=(("httplib2.Http", 1),),
    ),
    Rule(
        "TMO404", "{call} without timeout can block forever",
        "timeout=10",
        frozenset({"websocket.create_connection"}),  # the websocket-client package
        frozenset({"timeout"}),
        positional=(("websocket.create_connection", 1),),
    ),
    Rule(
        "TMO405", "{call} without timeout: requests can block forever",
        "timeout=30",
        INFLUXDB | frozenset(f"{n}.from_dsn" for n in INFLUXDB),
        frozenset({"timeout"}),
        positional=tuple((n, 7) for n in sorted(INFLUXDB)),
    ),
    Rule(
        "TMO502", "{call} without receive_timeout can block forever",
        "receive_timeout=30",
        _names("ldap3 ldap3.core.connection", "Connection"),
        frozenset({"receive_timeout"}),
        positional=(("ldap3.Connection", 21), ("ldap3.core.connection.Connection", 21)),
    ),
    Rule(
        "TMO501", "{call} without timeout can block forever",
        "timeout=30",
        frozenset({
            "socket.create_connection", "smtplib.SMTP", "smtplib.SMTP_SSL", "smtplib.LMTP",
            "http.client.HTTPConnection", "http.client.HTTPSConnection",
            "ftplib.FTP", "ftplib.FTP_TLS", "imaplib.IMAP4", "imaplib.IMAP4_SSL",
            "poplib.POP3", "poplib.POP3_SSL",
            "urllib.request.urlopen", "urllib.request.build_opener.open",
        }),
        frozenset({"timeout"}),
        positional=(
            ("socket.create_connection", 1), ("smtplib.SMTP", 3), ("ftplib.FTP", 4),
            ("imaplib.IMAP4", 2), ("poplib.POP3", 2), ("smtplib.LMTP", 4),
            ("http.client.HTTPConnection", 2), ("urllib.request.urlopen", 2),
            ("urllib.request.build_opener.open", 2),
            # positional only up to Python 3.11
            ("http.client.HTTPSConnection", 4), ("smtplib.SMTP_SSL", 5), ("ftplib.FTP_TLS", 7),
            ("imaplib.IMAP4_SSL", 5), ("poplib.POP3_SSL", 4),
        ),
        # these connect later, in connect(), if they get no host
        lazy=frozenset({
            "smtplib.SMTP", "smtplib.SMTP_SSL", "smtplib.LMTP", "ftplib.FTP", "ftplib.FTP_TLS",
        }),
    ),
    Rule(
        "TMO501", "{call} has no timeout argument and can block forever",
        "socket.setdefaulttimeout(30), or use urlopen with a timeout",
        frozenset({"urllib.request.urlretrieve"}),
        frozenset(),
    ),
    Rule(
        "TMO501", "{call} has no timeout argument and can block forever",
        "socket.setdefaulttimeout(30), or a transport that sets a timeout",
        _names("xmlrpc.client", "ServerProxy Server"),
        frozenset({"transport"}),
        positional=(("xmlrpc.client.ServerProxy", 1), ("xmlrpc.client.Server", 1)),
    ),
)


def _engine(
    driver: str, any_of: str, hint: str, problem: str = "can block forever", files: str = "", **options: bool
) -> Rule:
    """*files* are the settings that name a file which can set a timeout."""
    settings = any_of.split()
    message = f"{{call}}: {driver} without {settings[0]} {problem}"
    return Rule(
        "TMO205", message, f"connect_args={{{hint}}}",
        frozenset(), frozenset(settings),
        skip_if=frozenset({"creator", "async_creator", "pool", *files.split()}),
        url_args=("url",), url_position=0,
        nested=("connect_args", None), nested_message=message, nested_hint=f"{hint} to connect_args",
        **options,
    )


# SQLAlchemy passes the timeout on to the driver, and the URL says which driver
# that is. Drivers that are not here give up by themselves (psycopg), have no
# setting that helps (aiomysql) or were not measured.
ENGINES = _names("sqlalchemy sqlalchemy.engine sqlalchemy.engine.create sqlmodel", "create_engine") | _names(
    "sqlalchemy.ext.asyncio sqlalchemy.ext.asyncio.engine", "create_async_engine"
)
CONNECTING = "can block forever while connecting"
DRIVERS: dict[str, Rule] = {
    "postgresql+psycopg2": _engine(
        "psycopg2", "connect_timeout", '"connect_timeout": 5', CONNECTING, files="service", zero_is_forever=True
    ),
    "postgresql+asyncpg": _engine("asyncpg", "command_timeout", '"command_timeout": 60'),
    "postgresql+pg8000": _engine("pg8000", "timeout", '"timeout": 30'),
}
for _db in ("mysql", "mariadb"):
    DRIVERS[_db] = DRIVERS[f"{_db}+mysqldb"] = _engine(
        "MySQLdb", "read_timeout", '"connect_timeout": 5, "read_timeout": 30',
        files="read_default_file read_default_group",
    )
    # these two read other settings from such a file, but not read_timeout
    DRIVERS[f"{_db}+pymysql"] = _engine("PyMySQL", "read_timeout", '"read_timeout": 30')
    DRIVERS[f"{_db}+asyncmy"] = _engine("asyncmy", "read_timeout", '"read_timeout": 30')
    DRIVERS[f"{_db}+mysqlconnector"] = _engine(
        "mysql.connector", "connection_timeout connect_timeout", '"connection_timeout": 5', CONNECTING,
        files="option_files read_default_file",
    )
# SQLAlchemy 2.1 changed the driver of a plain "postgresql://" from psycopg2 to psycopg
DRIVERS["postgresql"] = replace(DRIVERS["postgresql+psycopg2"], fixed_in=("sqlalchemy", (2, 1)))
# for a URL that is not a literal: each of the settings above may be the right one
ANY_DRIVER = replace(
    DRIVERS["mysql"],
    any_of=frozenset().union(*(rule.any_of for rule in DRIVERS.values())),
    skip_if=frozenset().union(*(rule.skip_if for rule in DRIVERS.values())),
    hint="a timeout in connect_args, its name depends on the driver",
    nested_hint="a timeout to connect_args, its name depends on the driver",
)

BY_TARGET: dict[str, Rule] = {t: r for r in RULES for t in r.targets}

OPTIONAL_CODES = ("TMO901", "TMO902")  # only reported when asked for
CODES = (*sorted({r.code for r in (*RULES, *DRIVERS.values())}), *OPTIONAL_CODES)

# What a code is about, for people who see it without the message
TITLES = {
    "TMO101": "redis-py client without a timeout",
    "TMO102": "valkey client without a timeout",
    "TMO201": "asyncpg connection without a timeout for queries",
    "TMO202": "psycopg2 connection without a timeout for connecting",
    "TMO203": "MySQL connection without a read timeout",
    "TMO204": "mysql-connector connection without a timeout for connecting",
    "TMO205": "SQLAlchemy engine without a timeout for its driver",
    "TMO206": "Pinot connection without a timeout",
    "TMO301": "MongoDB client without a timeout",
    "TMO302": "memcached client without a timeout",
    "TMO401": "aiohttp timeout without a total or read limit",
    "TMO402": "urllib3 pool or timeout without a read limit",
    "TMO403": "httplib2 client without a timeout",
    "TMO404": "WebSocket connection without a timeout",
    "TMO405": "InfluxDB client without a timeout",
    "TMO501": "Standard library network call without a timeout",
    "TMO502": "LDAP connection without a timeout",
    "TMO901": "Timeout explicitly set to None",
    "TMO902": "URL that cannot be checked for a timeout",
}
