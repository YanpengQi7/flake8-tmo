import ast, textwrap
import pytest
from flake8_tmo.versions import for_file
from flake8_tmo.visitor import check

def codes(src, redis=(7, 4)):
    return [m.split()[0] for _, _, m in check(ast.parse(textwrap.dedent(src)), {"redis": redis}.get)]

BAD = [
 ("import redis\nredis.Redis(host='h')", "TMO101"),
 ("import redis as r\nr.Redis()", "TMO101"),
 ("from redis import Redis as R\nR('h', 6379)", "TMO101"),
 ("from redis import asyncio as aioredis\naioredis.Redis()", "TMO101"),
 ("import redis.asyncio as aioredis\naioredis.from_url('redis://h/0')", "TMO101"),
 ("import redis\nredis.Redis.from_url('redis://h/0')", "TMO101"),
 ("import redis\nredis.Redis(host='h', socket_connect_timeout=2)", "TMO101"),
 ("import valkey\nvalkey.Valkey()", "TMO102"),
 ("import asyncpg\nasync def f():\n    await asyncpg.create_pool(dsn, timeout=5)", "TMO201"),
 ("import psycopg2\npsycopg2.connect('host=h dbname=d')", "TMO202"),
 ("import psycopg2\npsycopg2.connect(host='h')", "TMO202"),
 ("import pymysql.cursors\npymysql.connect(host='h', connect_timeout=5)", "TMO203"),
 ("import mysql.connector\nmysql.connector.connect(host='h')", "TMO204"),
 ("from pymongo import MongoClient\nMongoClient('mongodb://h', serverSelectionTimeoutMS=5)", "TMO301"),
 ("from pymemcache.client.base import Client\nClient('h', connect_timeout=1)", "TMO302"),
 ("import aiohttp\naiohttp.ClientTimeout(connect=5)", "TMO401"),
 ("import smtplib\nsmtplib.SMTP('h', 25)", "TMO501"),
 ("import http.client\nhttp.client.HTTPSConnection('h')", "TMO501"),
 ("import redis\nredis.Redis(socket_timeout=None)", "TMO901"),
 ("import redis\nredis.from_url(URL)", "TMO902"),
]
GOOD = [
 "import redis\nredis.Redis(socket_timeout=2)",
 "import http.client\nhttp.client.HTTPConnection('h', 80, 10)",
 "import smtplib\nsmtplib.LMTP('h', 2003, None, None, 5)",
 "import redis\nredis.Redis('h', 6379, 0, None, 2)",
 "import redis\nredis.Redis(**cfg)",
 "import redis\nredis.Redis(*args)",
 "import redis\nredis.Redis(connection_pool=pool)",
 "import redis\nredis.from_url('redis://h/0?socket_timeout=2')",
 "from .redis import Redis\nRedis()",
 "from fakes import Redis\nRedis()",
 "Redis()",
 "import redis\ndef f(redis):\n    redis.Redis()",
 "import psycopg2\npsycopg2.connect('host=h connect_timeout=3')",
 "from pymongo import MongoClient\nMongoClient('mongodb://h/?timeoutMS=3000')",
 "import aiohttp\naiohttp.ClientTimeout(10)",
 "from ftplib import FTP\nftp = FTP()\nftp.connect('h', timeout=3)",
 "import psycopg2\npsycopg2.connect(host='h', async_=True)",
 "import aiohttp\naiohttp.ClientSession()",
 "import socket\nsocket.create_connection(('h', 1), 3)",
 "import socket, smtplib\nsocket.setdefaulttimeout(5)\nsmtplib.SMTP('h')",
]
@pytest.mark.parametrize("src,code", BAD)
def test_bad(src, code): assert codes(src) == [code]
@pytest.mark.parametrize("src", GOOD)
def test_good(src): assert codes(src) == []
@pytest.mark.parametrize("version,expected", [((7, 4), ["TMO101"]), ((7,), ["TMO101"]), ((8, 0), []), ((8,), []), (None, [])])
def test_redis_version(version, expected):
    assert codes("import redis\nredis.Redis()", redis=version) == expected

@pytest.mark.parametrize("deps,expected", [
    ('["redis>=5.0.1"]', (5, 0, 1)), ('["redis==7.4.1"]', (7, 4, 1)),
    ('["redis[hiredis]>=8.2.0"]', (8, 2, 0)), ('["redis"]', None), ('["types-redis>=4"]', None),
])
def test_declared_version(tmp_path, deps, expected):
    (tmp_path / "pyproject.toml").write_text(f"[project]\nname='x'\ndependencies={deps}\n")
    assert for_file(str(tmp_path / "a.py"), "redis") == expected


def test_malformed_url_does_not_crash():
    assert codes("import redis\nredis.from_url('redis://[x')") == ["TMO902"]


def test_lock_entry_without_version(tmp_path):
    (tmp_path / "uv.lock").write_text('[[package]]\nname = "redis"\n')
    assert for_file(str(tmp_path / "a.py"), "redis") is None
