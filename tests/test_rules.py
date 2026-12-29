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
 # clients built from a cluster, a sentinel or a psycopg2 pool
 ("from redis.cluster import RedisCluster\nRedisCluster(host='h')", "TMO101"),
 ("import redis\nredis.RedisCluster.from_url('redis://h')", "TMO101"),
 ("import redis\nredis.RedisCluster(url='redis://h')", "TMO101"),
 ("import redis.asyncio as r\nr.RedisCluster(host='h')", "TMO101"),
 ("from redis.sentinel import Sentinel\nSentinel([('h', 1)])", "TMO101"),
 ("from redis.asyncio import Sentinel\nSentinel([('h', 1)], socket_connect_timeout=1)", "TMO101"),
 ("import redis\nredis.Sentinel(s, sentinel_kwargs=None)", "TMO101"),
 # sentinel_kwargs replaces the other options while the master is looked up
 ("import redis\nredis.Sentinel(s, socket_timeout=1, sentinel_kwargs={'password': 'x'})", "TMO101"),
 ("import psycopg2.pool\npsycopg2.pool.SimpleConnectionPool(1, 5, host='h')", "TMO202"),
 ("from psycopg2 import pool\npool.ThreadedConnectionPool(1, 5, 'dbname=d')", "TMO202"),
 ("from psycopg2.pool import ThreadedConnectionPool as P\nP(1, 5, DSN)", "TMO902"),
 # a timeout of 0 that means "wait forever"
 ("import psycopg2\npsycopg2.connect(host='h', connect_timeout=0)", "TMO202"),
 ("import psycopg2\npsycopg2.connect(host='h', connect_timeout=-1)", "TMO202"),
 ("import psycopg2\npsycopg2.connect(host='h', connect_timeout='0')", "TMO202"),
 ("import psycopg2\npsycopg2.connect('host=h connect_timeout=0')", "TMO202"),
 ("import psycopg2\npsycopg2.connect('postgresql://h/d?connect_timeout=0')", "TMO202"),
 ("from pymongo import MongoClient\nMongoClient('h', socketTimeoutMS=0)", "TMO301"),
 ("from pymongo import MongoClient\nMongoClient('mongodb://h/?timeoutMS=0')", "TMO301"),
 ("import aiohttp\naiohttp.ClientTimeout(total=0)", "TMO401"),
 ("import socket, smtplib\nsocket.setdefaulttimeout(None)\nsmtplib.SMTP('h')", "TMO501"),
 ("from pymongo import MongoClient\nMongoClient(['a', 'b'])", "TMO301"),
 ("from pymongo import MongoClient\nMongoClient(['a', B])", "TMO902"),
 # the same name used for something else, where it does not matter
 ("import redis\nredis = redis.Redis(host='h')", "TMO101"),
 ("import redis\nclass A:\n    redis = redis.Redis()", "TMO101"),
 ("import redis\ndef f(redis): pass\ndef g(): return redis.Redis()", "TMO101"),
 ("import redis\ndef g(): return redis.Redis()\ndef f():\n    redis = 1", "TMO101"),
 ("import redis\nx = [redis for redis in y]\nredis.Redis()", "TMO101"),
 ("import redis\nf = lambda redis: redis\nredis.Redis()", "TMO101"),
 ("from psycopg2 import connect\nclass Db:\n    def connect(self):\n        return connect(host='h')", "TMO202"),
 ("from psycopg2 import connect\nclass Db:\n    connect = 1\n    class In:\n        c = connect(host='h')", "TMO202"),
 ("from psycopg2 import connect\nclass Db:\n    c = connect(host='h')\n    def connect(self): pass", "TMO202"),
 ("try:\n    import redis\nexcept ImportError:\n    redis = None\nredis.Redis()", "TMO101"),
 ("def f():\n    import redis\n    return redis.Redis()\ndef g():\n    import redis.asyncio as redis", "TMO101"),
 ("import redis\n@deco(redis.Redis())\ndef f(redis): pass", "TMO101"),
 ("import redis\ndef f(redis=redis.Redis()): pass", "TMO101"),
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
 "import socket, smtplib\nsocket.setdefaulttimeout(t)\nsmtplib.SMTP('h')",
 "import redis\nredis.RedisCluster(host='h', socket_timeout=1)",
 "import redis\nredis.RedisCluster(url='redis://h?socket_timeout=1')",
 "import redis\nredis.Sentinel(s, socket_timeout=1)",
 "import redis\nredis.Sentinel(s, sentinel_kwargs={'socket_timeout': 1})",
 "import redis\nredis.Sentinel(s, 0, {'socket_timeout': 1})",
 "import redis\nredis.Sentinel(s, sentinel_kwargs=kw)",
 "import redis\nredis.Sentinel(s, sentinel_kwargs={**kw})",
 "import redis.asyncio as redis\nredis.Redis('h', 6379, 0, None, 2)",
 "from psycopg2.pool import SimpleConnectionPool\nSimpleConnectionPool(1, 5, host='h', connect_timeout=3)",
 "from psycopg2.pool import SimpleConnectionPool\nSimpleConnectionPool(1, 5, 'host=h connect_timeout=3')",
 "import psycopg2\npsycopg2.connect('host = h connect_timeout = 3')",
 "from pymongo import MongoClient\nMongoClient('h', timeoutMS=0, socketTimeoutMS=5)",
 "import aiohttp\naiohttp.ClientTimeout(None, 5, 10)",
 "import aiohttp\naiohttp.ClientTimeout(total=0, sock_read=5)",
 "from pymongo import MongoClient\nMongoClient(['a', 'mongodb://b/?timeoutMS=5'])",
 # the name means something else by the time it is called
 "import redis\nredis = Fake()\nredis.Redis()",
 "import redis\nredis = Fake()\ndef f(): redis.Redis()",
 "import redis\ndef f(): redis.Redis()\nredis = Fake()",
 "import redis\ndef f():\n    global redis\n    redis = Fake()\nredis.Redis()",
 "def f():\n    import redis\n    def g():\n        nonlocal redis\n        redis = Fake()\n    redis.Redis()",
 "import redis\ndef f(x):\n    if x:\n        redis = Fake()\n    redis.Redis()",
 "import redis\ndef f(redis):\n    def g(): redis.Redis()",
 "import redis\ndef f(redis): return [redis.Redis() for _ in x]",
 "import redis\n[redis.Redis() for redis in x]",
 "import redis\nfor redis in x: redis.Redis()",
 "import redis\nwith x as redis: redis.Redis()",
 "import redis\ntry: pass\nexcept E as redis: redis.Redis()",
 "import redis\nif (redis := x): redis.Redis()",
 "import redis\n[redis := x for _ in y]\nredis.Redis()",
 "import redis\nmatch x:\n    case {'a': redis}: redis.Redis()",
 "import redis\nmatch x:\n    case {**redis}: redis.Redis()",
 "import redis\ndef redis(): return redis.Redis()",
 "import redis\nclass A:\n    redis = 1\n    x = redis.Redis()",
 "if x:\n    from redis import Redis\nelse:\n    from fakes import Redis\nRedis()",
 "if x:\n    from redis import Redis\nelse:\n    from .fakes import Redis\nRedis()",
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


@pytest.mark.parametrize("name,text,expected", [
    # pip-compile with hashes, comments, line endings
    ("requirements.txt", "redis==5.0.0 \\\n    --hash=sha256:aa \\\n    --hash=sha256:bb\n    # via app\n", (5, 0, 0)),
    ("requirements.txt", "redis==5.0.0 \\\r\n    --hash=sha256:aa\r\n", (5, 0, 0)),
    ("requirements.txt", "redis==5.0.0 --hash=sha256:aa", (5, 0, 0)),
    ("requirements.txt", "redis>=5  # cache", (5,)),
    ("requirements.txt", "redis>=5.0,==7.*", (7,)),
    ("requirements/prod.txt", "redis==5.0.0", (5, 0, 0)),
    ("setup.cfg", "[options]\ninstall_requires =\n    redis>=5\n", (5,)),
    ("setup.cfg", "[options]\ninstall_requires = redis>=5; flask\n", (5,)),
    ("setup.cfg", "[options.extras_require]\ncache = redis>=5\n", (5,)),
    ("setup.cfg", "not an ini file", None),
    ("Pipfile", '[packages]\nredis = "==5.0"\n', (5, 0)),
    ("Pipfile", '[dev-packages]\nredis = {version = "~=5.0", extras = ["hiredis"]}\n', (5, 0)),
    ("Pipfile", '[packages]\nredis = "*"\n', None),
    ("pyproject.toml", '[tool.poetry.dependencies]\nredis = "^5.0.1"\n', (5, 0, 1)),
    ("pyproject.toml", '[tool.poetry.dependencies]\nredis = "~5.1"\n', (5, 1)),
    ("pyproject.toml", '[tool.poetry.dependencies]\nredis = "5.1"\n', (5, 1)),
    ("pyproject.toml", '[tool.poetry.dependencies]\nredis = "5.*"\n', (5,)),
    ("pyproject.toml", '[tool.poetry.dependencies]\nredis = "*"\n', None),
    ("pyproject.toml", '[tool.poetry.dependencies]\nredis = ">=5.1 <7"\n', (5, 1)),
    ("pyproject.toml", '[tool.poetry.dependencies]\nredis = "^8.0 || ^5.0"\n', (5, 0)),
    ("pyproject.toml", '[tool.poetry.dependencies]\nredis = {version = "^5.0", optional = true}\n', (5, 0)),
    ("pyproject.toml", '[tool.poetry.dependencies]\nredis = [{version = "^8"}, {version = "^5.0"}]\n', (5, 0)),
    ("pyproject.toml", '[tool.poetry.dependencies]\nredis = {git = "https://example.com/redis.git"}\n', None),
    ("pyproject.toml", '[tool.poetry.group.dev.dependencies]\nredis = "^5.0"\n', (5, 0)),
    ("pyproject.toml", '[tool.poetry.dev-dependencies]\nredis = "^5.0"\n', (5, 0)),
    # valid TOML with the wrong shape must not crash flake8
    ("pyproject.toml", 'project = "x"\n', None),
    ("pyproject.toml", 'project = {dependencies = "redis", optional-dependencies = [1]}\n', None),
    ("pyproject.toml", 'tool = {poetry = {dependencies = 1, group = {dev = 1}}}\n', None),
    ("pyproject.toml", 'dependency-groups = 1\n', None),
    ("uv.lock", 'package = "x"\n', None),
    ("uv.lock", 'package = [1, {name = 1}, {name = "redis", version = 1}]\n', None),
])
def test_dependency_files(tmp_path, name, text, expected):
    path = tmp_path / name
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(text.encode())
    assert for_file(str(tmp_path / "a.py"), "redis") == expected


@pytest.mark.parametrize("include", ["-r deps/base.txt", "-rdeps/base.txt", "--requirement deps/base.txt", "--requirement=deps/base.txt"])
def test_included_requirements(tmp_path, include):
    (tmp_path / "requirements.txt").write_text(f"{include}\n-r missing.txt\n-r https://example.com/r.txt\n")
    (tmp_path / "deps").mkdir()
    (tmp_path / "deps/base.txt").write_text("-r more.txt\n-r ../requirements.txt\n")
    (tmp_path / "deps/more.txt").write_text("redis==5.0.0\n")
    assert for_file(str(tmp_path / "a.py"), "redis") == (5, 0, 0)


@pytest.mark.parametrize("spec,expected", [
    ("<8", ["TMO101"]), ("<6", ["TMO101"]), ("<8.0.0", ["TMO101"]), ("<=7.4", ["TMO101"]), ("<8,!=7.1", ["TMO101"]),
    # like a plain "redis", these get the fixed version on a fresh install
    ("<9", []), ("<8.1", []), ("<=8", []), ("!=7.1", []), ("", []),
])
def test_only_an_upper_limit(tmp_path, spec, expected):
    (tmp_path / "requirements.txt").write_text(f"redis{spec}\n")
    tree = ast.parse("import redis\nredis.Redis()")
    found = check(tree, lambda package: for_file(str(tmp_path / "a.py"), package))
    assert [m.split()[0] for _, _, m in found] == expected


def test_malformed_url_does_not_crash():
    assert codes("import redis\nredis.from_url('redis://[x')") == ["TMO902"]


def test_lock_entry_without_version(tmp_path):
    (tmp_path / "uv.lock").write_text('[[package]]\nname = "redis"\n')
    assert for_file(str(tmp_path / "a.py"), "redis") is None
