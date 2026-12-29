from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    code: str
    message: str                      # {call} is filled in with the resolved name
    targets: frozenset[str]           # canonical dotted names
    any_of: frozenset[str]            # one of these keywords is enough
    positional: tuple[tuple[str, int], ...] = ()  # (target, 0-based index)
    skip_if: frozenset[str] = frozenset()         # keywords that hide the config
    url_args: tuple[str, ...] = ()    # keyword names that may hold a URL/DSN
    url_position: int | None = None   # positional index of that URL/DSN
    lazy: frozenset[str] = frozenset()  # with no arguments, these do not connect yet
    fixed_in: tuple[str, tuple[int, ...]] | None = None
    zero_is_forever: bool = False     # the library reads 0 as "no timeout"
    nested: tuple[str, int] | None = None  # (keyword, index) of a dict used instead of the keywords
    nested_message: str = ""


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

RULES: tuple[Rule, ...] = (
    Rule(
        "TMO101", "{call} without socket_timeout can block forever (redis-py < 8)",
        REDIS_SYNC | REDIS_ASYNC | REDIS_POOL,
        frozenset({"socket_timeout"}),
        positional=tuple((n, 4) for n in sorted(REDIS_SYNC | REDIS_ASYNC)),
        skip_if=frozenset({"connection_pool"}),
        fixed_in=("redis", (8, 0)),
    ),
    Rule(
        "TMO101", "{call} without socket_timeout can block forever (redis-py < 8)",
        REDIS_URL | frozenset(f"{n}.from_url" for n in REDIS_POOL | REDIS_CLUSTER),
        frozenset({"socket_timeout"}),
        url_args=("url",), url_position=0,
        fixed_in=("redis", (8, 0)),
    ),
    Rule(
        "TMO101", "{call} without socket_timeout can block forever (redis-py < 8)",
        REDIS_CLUSTER,
        frozenset({"socket_timeout"}),
        url_args=("url",),
        fixed_in=("redis", (8, 0)),
    ),
    Rule(
        "TMO101", "{call} without socket_timeout can block forever (redis-py < 8)",
        _names("redis redis.sentinel redis.asyncio redis.asyncio.sentinel", "Sentinel"),
        frozenset({"socket_timeout"}),
        fixed_in=("redis", (8, 0)),
        nested=("sentinel_kwargs", 2),
        nested_message="{call}: sentinel_kwargs without socket_timeout can block forever (redis-py < 8)",
    ),
    Rule(
        "TMO102", "{call} without socket_timeout can block forever",
        _names("valkey valkey.client", "Valkey StrictValkey"),
        frozenset({"socket_timeout"}),
        positional=tuple((n, 4) for n in sorted(_names("valkey valkey.client", "Valkey StrictValkey"))),
        skip_if=frozenset({"connection_pool"}),
    ),
    Rule(
        "TMO201", "{call} without command_timeout: queries can block forever",
        frozenset({"asyncpg.connect", "asyncpg.create_pool"}),
        frozenset({"command_timeout"}),
    ),
    Rule(
        "TMO202", "{call} without connect_timeout can block forever while connecting",
        frozenset({"psycopg2.connect"}),
        frozenset({"connect_timeout"}),
        skip_if=frozenset({"async_", "async"}),  # libpq ignores connect_timeout there
        url_args=("dsn",), url_position=0,
        zero_is_forever=True,
    ),
    Rule(
        "TMO202", "{call} without connect_timeout can block forever while connecting",
        _names("psycopg2.pool", "SimpleConnectionPool ThreadedConnectionPool"),
        frozenset({"connect_timeout"}),
        skip_if=frozenset({"async_", "async"}),
        url_args=("dsn",), url_position=2,  # after minconn and maxconn
        zero_is_forever=True,
    ),
    Rule(
        "TMO203", "{call} without read_timeout can block forever",
        frozenset({"pymysql.connect", "pymysql.Connect", "pymysql.connections.Connection"}),
        frozenset({"read_timeout"}),
    ),
    Rule(
        "TMO204", "{call} without connection_timeout can block forever",
        frozenset({"mysql.connector.connect"}),
        frozenset({"connection_timeout", "connect_timeout"}),
        skip_if=frozenset({"option_files"}),
    ),
    Rule(
        "TMO301", "{call} without timeoutMS or socketTimeoutMS: operations can block forever",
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
        frozenset({"aiohttp.ClientTimeout", "aiohttp.client.ClientTimeout"}),
        frozenset({"total", "sock_read"}),
        positional=tuple(
            (n, i) for n in ("aiohttp.ClientTimeout", "aiohttp.client.ClientTimeout") for i in (0, 2)
        ),
        zero_is_forever=True,
    ),
    Rule(
        "TMO501", "{call} without timeout can block forever",
        frozenset({
            "socket.create_connection", "smtplib.SMTP", "smtplib.SMTP_SSL", "smtplib.LMTP",
            "http.client.HTTPConnection", "http.client.HTTPSConnection",
            "ftplib.FTP", "ftplib.FTP_TLS", "imaplib.IMAP4", "imaplib.IMAP4_SSL",
            "poplib.POP3", "poplib.POP3_SSL",
        }),
        frozenset({"timeout"}),
        positional=(
            ("socket.create_connection", 1), ("smtplib.SMTP", 3), ("ftplib.FTP", 4),
            ("imaplib.IMAP4", 2), ("poplib.POP3", 2), ("smtplib.LMTP", 4),
            ("http.client.HTTPConnection", 2),
            # positional only up to Python 3.11
            ("http.client.HTTPSConnection", 4), ("smtplib.SMTP_SSL", 5), ("ftplib.FTP_TLS", 7),
        ),
        lazy=frozenset({
            "smtplib.SMTP", "smtplib.SMTP_SSL", "smtplib.LMTP", "ftplib.FTP", "ftplib.FTP_TLS",
        }),
    ),
)
BY_TARGET: dict[str, Rule] = {t: r for r in RULES for t in r.targets}

OPTIONAL_CODES = ("TMO901", "TMO902")  # only reported when asked for
CODES = (*sorted({r.code for r in RULES}), *OPTIONAL_CODES)
