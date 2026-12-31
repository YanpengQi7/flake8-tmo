import ast, textwrap
import pytest
from flake8_tmo.versions import for_file
from flake8_tmo.visitor import check

def codes(src, redis=(7, 4)):
    return [m.split()[0] for _, _, m in check(ast.parse(textwrap.dedent(src)), {"redis": redis}.get)]

BAD = [
 ("import pinotdb\npinotdb.connect(host='h', port=8099)", "TMO206"),
 ("from pinotdb import connect_async\nconnect_async('h', timeout=0)", "TMO206"),
 ("import xmlrpc.client\nxmlrpc.client.ServerProxy(url, allow_none=True)", "TMO501"),
 ("import xmlrpc.client as x\nx.Server(url)", "TMO501"),
 # a None that a type checker accepts, as in Ray
 ("from typing import Any, cast\ntry:\n    import redis\nexcept ImportError:\n    redis = cast(Any, None)\ndef f(): redis.Redis()", "TMO101"),
 ("import typing as t\ntry:\n    import redis\nexcept ImportError:\n    redis = t.cast(t.Any, None)\nredis.Redis()", "TMO101"),
 ("import influxdb\ninfluxdb.InfluxDBClient('h', 8086)", "TMO405"),
 ("from influxdb import DataFrameClient\nDataFrameClient(host='h', retries=5)", "TMO405"),
 ("from influxdb import InfluxDBClient\nInfluxDBClient.from_dsn('influxdb://h/db')", "TMO405"),
 ("import ldap3\nldap3.Connection(ldap3.Server('h'), client_strategy=ldap3.SAFE_SYNC)", "TMO502"),
 ("import urllib3\nshow(urllib3.HTTPSConnectionPool('h'))", "TMO402"),
 ("import urllib3\nurllib3.PoolManager().request('GET', URL)", "TMO402"),
 ("import urllib3\nurllib3.PoolManager(num_pools=5, retries=2)", "TMO402"),
 ("from urllib3.poolmanager import ProxyManager\nProxyManager(URL)", "TMO402"),
 ("from urllib3 import HTTPSConnectionPool\nHTTPSConnectionPool('h', 443)", "TMO402"),
 ("import urllib3\nurllib3.request('GET', URL, timeout=urllib3.Timeout(connect=2))", "TMO402"),
 ("import httplib2\nhttplib2.Http('.cache')", "TMO403"),
 ("import websocket\nws = websocket.create_connection('wss://h')", "TMO404"),
 ("import socket, websocket\nsocket.setdefaulttimeout(5)\nwebsocket.create_connection('wss://h')", "TMO404"),
 ("import ldap3\nldap3.Connection(ldap3.Server('h'), 'u', 'p', auto_bind=True)", "TMO502"),
 ("from ldap3 import Server, Connection\ns = Server('h', get_info='ALL')\nConnection(s)", "TMO502"),
 ("import urllib3\nurllib3.PoolManager(timeout=None)", "TMO901"),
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
 # 0.3.0: more clients
 ("from valkey.cluster import ValkeyCluster\nValkeyCluster(host='h')", "TMO102"),
 ("import valkey\nvalkey.ValkeyCluster(url='valkey://h')", "TMO102"),
 ("import valkey\nvalkey.Sentinel([('h', 1)])", "TMO102"),
 ("from valkey.sentinel import Sentinel\nSentinel(s, socket_timeout=1, sentinel_kwargs={'password': 'x'})", "TMO102"),
 ("import MySQLdb\nMySQLdb.connect(host='h')", "TMO203"),
 ("import MySQLdb\nMySQLdb.connect(host='h', connect_timeout=5)", "TMO203"),
 ("from MySQLdb.connections import Connection\nConnection(host='h')", "TMO203"),
 ("import asyncmy\nasync def f(): await asyncmy.connect(host='h', connect_timeout=5)", "TMO203"),
 ("import asyncmy\nasync def f(): await asyncmy.create_pool(host='h')", "TMO203"),
 ("from urllib.request import urlopen\nurlopen('http://h')", "TMO501"),
 ("import urllib.request\nurllib.request.urlopen(req, data)", "TMO501"),
 ("import urllib.request\nurllib.request.urlopen(url, timeout=None)", "TMO901"),
 # SQLAlchemy: the driver in the URL decides
 ("from sqlalchemy import create_engine\ncreate_engine('postgresql+psycopg2://h/d')", "TMO205"),
 ("import sqlalchemy as sa\nsa.create_engine('mysql+pymysql://h/d', pool_pre_ping=True)", "TMO205"),
 ("import sqlalchemy as sa\nsa.create_engine('mysql+pymysql://h/d?connect_timeout=5')", "TMO205"),
 ("import sqlalchemy as sa\nsa.create_engine(url='mysql://h/d')", "TMO205"),
 ("import sqlalchemy as sa\nsa.create_engine('mariadb+mysqldb://h/d', connect_args={'connect_timeout': 5})", "TMO205"),
 ("import sqlalchemy as sa\nsa.create_engine('mysql+mysqlconnector://h/d')", "TMO205"),
 ("import sqlalchemy as sa\nsa.create_engine('postgresql+pg8000://h/d')", "TMO205"),
 ("from sqlalchemy.engine import create_engine\ncreate_engine('postgresql+psycopg2://h/d', connect_args={'sslmode': 'require'})", "TMO205"),
 ("from sqlalchemy.ext.asyncio import create_async_engine\ncreate_async_engine('postgresql+asyncpg://h/d')", "TMO205"),
 ("from sqlalchemy.ext.asyncio import create_async_engine\ncreate_async_engine('mysql+asyncmy://h/d')", "TMO205"),
 ("from sqlmodel import create_engine\ncreate_engine('postgresql+psycopg2://h/d')", "TMO205"),
 ("import sqlalchemy as sa\nsa.create_engine('postgresql+psycopg2://h/d', connect_args={'connect_timeout': 0})", "TMO205"),
 ("import sqlalchemy as sa\nsa.create_engine('postgresql+psycopg2://h/d?connect_timeout=0')", "TMO205"),
 ("import sqlalchemy as sa\nsa.create_engine('mysql+pymysql://h/d', connect_args={'read_timeout': None})", "TMO901"),
 ("import sqlalchemy as sa\nsa.create_engine(settings.DATABASE_URL)", "TMO902"),
 ("import sqlalchemy as sa\nsa.create_engine(URL, connect_args={'sslmode': 'require'})", "TMO902"),
 ("import sqlalchemy as sa\nsa.create_engine(f'{scheme}://h/d')", "TMO902"),
 # SQLAlchemy's own tests: Oracle, reported as MySQL because the URL has options
 ("import sqlalchemy as sa\nurl = f'oracle+{name}://u:p@h/?service_name=hr'\nsa.create_engine(url)", "TMO902"),
 ("import sqlalchemy as sa\nsa.create_engine(f'{scheme}://h/d?charset=utf8')", "TMO902"),
 # the call of the proxy itself, as in the tests of CPython, does not make a second one
 ("import xmlrpc.client\np = xmlrpc.client.ServerProxy(url)\np('close')()\np('transport')", "TMO501"),
 ("import xmlrpc.client\ndef f():\n    with xmlrpc.client.ServerProxy(url) as p: p('transport').close()", "TMO501"),
 # f-strings, where the text around the values is enough to tell
 ("import sqlalchemy as sa\nsa.create_engine(f'postgresql+psycopg2://{u}:{p}@{h}:{port}/{db}')", "TMO205"),
 ("import sqlalchemy as sa\nsa.create_engine(f'postgresql+psycopg2://{u}:{p}@{h}/{db}?sslmode={mode}')", "TMO205"),
 ("import redis\nredis.from_url(f'redis://{host}:{port}/0')", "TMO101"),
 ("import redis\nredis.from_url(f'redis://{host}:{port}')", "TMO101"),
 ("import redis\nredis.from_url(f'redis://{host}')", "TMO902"),
 ("import redis\nredis.from_url(f'redis://{host}/{db}{options}')", "TMO902"),
 ("import redis\nredis.from_url(f'redis://{host}/0?{options}')", "TMO902"),
 ("import redis\nredis.from_url(f'redis://{host}/0?a=1&{key}=2')", "TMO902"),
 ("import redis\nredis.from_url(f'{url}/0')", "TMO902"),
 # made without a host, connected later
 ("import ftplib\nftplib.FTP().connect('h')", "TMO501"),
 ("from ftplib import FTP\nftp = FTP()\nftp.connect('h', 21)", "TMO501"),
 ("from ftplib import FTP_TLS\nwith FTP_TLS() as ftp:\n    ftp.connect('h')", "TMO501"),
 ("import smtplib\ns = smtplib.SMTP()\ns.connect('h')", "TMO501"),
 ("import ftplib\nclass A:\n    def f(self):\n        self.c = ftplib.FTP()\n        self.c.connect('h')", "TMO501"),
 ("import ftplib\nclass A:\n    def f(self):\n        if self.c is None:\n            self.c = ftplib.FTP()\n            if x:\n                self.c.connect(h, p)", "TMO501"),
 ("import ftplib\nclass A:\n    def f(self):\n        self.c = None\n        self.c = ftplib.FTP()\n        self.c.connect('h')", "TMO501"),
 # airflow's FTPHook: made in one of two ways, both without a timeout
 ("import ftplib\nclass A:\n    def f(self):\n        if x:\n            self.c = ftplib.FTP(encoding=x)\n        else:\n            self.c = ftplib.FTP()\n        self.c.connect(h, p)", "TMO501"),
 ("import ftplib\nftp: ftplib.FTP = ftplib.FTP(encoding='utf-8')\ndef f(): ftp.connect('h')", "TMO501"),
 ("import smtplib\ns = smtplib.SMTP(host='h')\ns.connect('h')", "TMO501"),  # once, not twice
 ("import ftplib\nftplib.FTP().connect('h', timeout=None)", "TMO901"),
 ("import ftplib\nftplib.FTP(timeout=None).connect('h')", "TMO901"),
 # mlflow's FTP client
 ("from contextlib import closing\nfrom ftplib import FTP\nwith closing(FTP()) as ftp: ftp.connect('h')", "TMO501"),
 # urllib without urlopen, and the pool of mysql-connector
 ("import urllib.request\nurllib.request.urlretrieve(url, 'f')", "TMO501"),
 ("from urllib.request import urlretrieve\nurlretrieve('https://h/x')", "TMO501"),
 ("from urllib.request import build_opener\nbuild_opener().open(url)", "TMO501"),
 # django's "startproject --template"
 ("from urllib.request import build_opener\ndef f():\n    o = build_opener()\n    o.addheaders = [h]\n    with o.open(url) as r: pass", "TMO501"),
 ("from urllib.request import build_opener\nbuild_opener().open(url, timeout=None)", "TMO901"),
 ("from mysql.connector.pooling import MySQLConnectionPool\nMySQLConnectionPool(pool_size=5, host='h')", "TMO204"),
 ("import mysql.connector.pooling\nmysql.connector.pooling.MySQLConnectionPool(host='h')", "TMO204"),
 # a socket that is read, or whose timeout is set for something else
 ("import socket\ns = socket.create_connection(a)\ns.recv(1)", "TMO501"),
 ("import socket\nwith socket.create_connection(a) as s: s.recv(1)", "TMO501"),
 ("import socket\ns = socket.create_connection(a)\ns.settimeout(None)", "TMO501"),
 ("import socket\ns = socket.create_connection(a)\ndef f(s): s.settimeout(5)", "TMO501"),
 # only one of the two sockets, or clients, gets a timeout
 ("import socket\ns = socket.create_connection(a)\ns.recv(1)\ns = socket.create_connection(b)\ns.settimeout(5)", "TMO501"),
 ("import socket\nwith socket.create_connection(a) as s: s.recv(1)\nwith socket.create_connection(b) as s: s.settimeout(5)", "TMO501"),
 ("import socket\nif x:\n    s = socket.create_connection(a)\n    s.recv(1)\nelse:\n    s = socket.create_connection(b)\n    s.settimeout(5)", "TMO501"),
 ("import socket\ntry:\n    s = socket.create_connection(a)\n    s.recv(1)\nexcept OSError:\n    s = socket.create_connection(b)\n    s.settimeout(5)", "TMO501"),
 ("import http.client\nc = http.client.HTTPConnection('a')\nc = http.client.HTTPConnection('b')\nc.timeout = 5", "TMO501"),
 # too late: it has waited, or connected, before
 ("import socket\ns = socket.create_connection(a)\ns.recv(1)\ns.settimeout(5)", "TMO501"),
 ("import socket\nclass A:\n    def f(self):\n        self.s = socket.create_connection(a)\n        self.s.recv(1)\n        self.s.settimeout(5)", "TMO501"),
 ("import http.client\nc = http.client.HTTPConnection('h')\nc.request('GET', '/')\nc.timeout = 5", "TMO501"),
 # PyMySQL and asyncmy do not read read_timeout from the file
 ("import sqlalchemy as sa\nsa.create_engine('mysql+pymysql://h/d?read_default_file=~/.my.cnf')", "TMO205"),
 ("import sqlalchemy as sa\nsa.create_engine('mysql+pymysql://h/d', connect_args={'read_default_file': '~/.my.cnf'})", "TMO205"),
 ("from sqlalchemy.ext.asyncio import create_async_engine as c\nc('mysql+asyncmy://h/d', connect_args={'read_default_group': 'app'})", "TMO205"),
 ("import smtplib\ns = smtplib.SMTP('h')\ns.sock.settimeout(5)", "TMO501"),  # waits for the greeting in SMTP()
 ("import websocket\ns = websocket.create_connection('ws://h')\ns.settimeout(5)", "TMO404"),  # the same
 ("import http.client\nc = http.client.HTTPConnection('h')\nc.timeout = None", "TMO501"),
 ("from urllib.request import urlopen\nurlopen('http://' + host)", "TMO501"),
 ("import sqlalchemy as sa\nsa.create_engine('mysql://h/d', connect_args={'charset': 'utf8'})", "TMO205"),
]
GOOD = [
 "import pinotdb\npinotdb.connect(host='h', timeout=5)",
 "import pinotdb\npinotdb.connect(host='h', session=session)",
 "import pinotdb\npinotdb.connect(**config)",
 "import xmlrpc.client\nxmlrpc.client.ServerProxy(url, transport=TimeoutTransport(5))",
 "import xmlrpc.client\nxmlrpc.client.ServerProxy(url, TimeoutTransport(5))",
 "import socket, xmlrpc.client\nsocket.setdefaulttimeout(5)\nxmlrpc.client.ServerProxy(url)",
 # a cast of something else may be another client
 "from typing import Any, cast\ntry:\n    import redis\nexcept ImportError:\n    redis = cast(Any, fake)\nredis.Redis()",
 "import influxdb\ninfluxdb.InfluxDBClient('h', timeout=5)",
 "import influxdb\ninfluxdb.InfluxDBClient('h', 8086, 'u', 'p', 'db', False, False, 5)",
 "import influxdb\ninfluxdb.InfluxDBClient.from_dsn(DSN, timeout=5)",
 "import influxdb\ninfluxdb.InfluxDBClient(**config)",
 "import influxdb_client\ninfluxdb_client.InfluxDBClient(url='http://h')",  # 2.x, 10 s by default
 # never connects: a fake server, and a pool that is only shown in an error message
 "import ldap3\nldap3.Connection(ldap3.Server('h'), client_strategy=ldap3.MOCK_SYNC)",
 "from ldap3 import MOCK_ASYNC, Connection, Server\nConnection(Server('h'), client_strategy=MOCK_ASYNC)",
 "from urllib3 import HTTPSConnectionPool\nfrom urllib3.exceptions import ReadTimeoutError\nstr(ReadTimeoutError(HTTPSConnectionPool('h', 443), None, 'x'))",
 "import urllib3\nurllib3.PoolManager(timeout=5)",
 "import urllib3\nurllib3.request('GET', URL)",  # 3 s by default
 "import urllib3\nurllib3.HTTPConnectionPool('h', 80, 5)",
 "import urllib3\nurllib3.PoolManager(**options)",
 "import urllib3\nurllib3.Timeout(connect=2, read=5)",
 "import urllib3\nurllib3.Timeout(5)",
 # the timeout is given with each request
 "import urllib3\nhttp = urllib3.PoolManager()\ndef f(): return http.request('GET', URL, timeout=5)",
 "import urllib3\nhttp = urllib3.PoolManager()\ndef f(**kw): return http.urlopen('GET', URL, **kw)",
 # requests gives a timeout to each request, or none, whatever the pool says
 "from urllib3 import PoolManager\nclass A(HTTPAdapter):\n    def init_poolmanager(self, n, m, block=False):\n        self.poolmanager = PoolManager(num_pools=n)",
 "import socket, urllib3, httplib2\nsocket.setdefaulttimeout(5)\nurllib3.PoolManager()\nhttplib2.Http()",
 "import httplib2\nhttplib2.Http(timeout=5)",
 "import httplib2\nhttplib2.Http(None, 5)",
 "import websocket\nwebsocket.create_connection('wss://h', timeout=5)",
 "import websocket\nwebsocket.setdefaulttimeout(5)\nwebsocket.create_connection('wss://h')",
 "import ldap3\nldap3.Connection(ldap3.Server('h'), receive_timeout=5)",
 # ldap3 keeps the connect_timeout of the server on the socket
 "import ldap3\nldap3.Connection(ldap3.Server('h', connect_timeout=5))",
 # the server is made somewhere else
 "import ldap3\ndef f(server): return ldap3.Connection(server)",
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
 # these have a default timeout, or no setting that would help
 "import psycopg\npsycopg.connect(host='h')",
 "import aiomysql\naiomysql.connect(host='h')",
 "import paramiko\nc = paramiko.SSHClient()\nc.connect('h')",
 "import valkey\nvalkey.from_url('valkey://h')",
 "import valkey.asyncio as v\nv.ValkeyCluster(host='h')",
 "from valkey.cluster import ValkeyCluster\nValkeyCluster(host='h', socket_timeout=1)",
 "import valkey\nvalkey.ValkeyCluster(url='valkey://h?socket_timeout=1')",
 "import valkey\nvalkey.Sentinel(s, sentinel_kwargs={'socket_timeout': 1})",
 "import MySQLdb\nMySQLdb.connect(host='h', read_timeout=5)",
 "import MySQLdb\nMySQLdb.connect(read_default_file='~/.my.cnf')",
 "import MySQLdb\nMySQLdb.connect(**cfg)",
 "from urllib.request import urlopen\nurlopen('http://h', timeout=5)",
 "from urllib.request import urlopen\nurlopen('http://h', None, 5)",
 "import urllib.request, socket\nsocket.setdefaulttimeout(5)\nurllib.request.urlopen('http://h')",
 "from urllib.request import urlopen\nurlopen('file:///etc/hosts')",
 "import sqlalchemy as sa\nsa.create_engine('sqlite://')",
 "import sqlalchemy as sa\nsa.create_engine(f'sqlite:///{path}')",
 "import sqlalchemy as sa\nsa.create_engine('mssql+pyodbc://h/d')",
 "import sqlalchemy as sa\nsa.create_engine('postgresql+psycopg://h/d')",
 "import sqlalchemy as sa\nsa.create_engine('mysql+aiomysql://h/d')",
 "import sqlalchemy as sa\nsa.create_engine('postgresql+psycopg2://h/d', connect_args={'connect_timeout': 5})",
 "import sqlalchemy as sa\nsa.create_engine('postgresql+psycopg2://h/d?connect_timeout=5')",
 "import sqlalchemy as sa\nsa.create_engine(f'postgresql+psycopg2://{u}:{p}@{h}/d?connect_timeout={t}')",
 "import sqlalchemy as sa\nsa.create_engine('mysql+pymysql://h/d', connect_args={'read_timeout': t})",
 "import sqlalchemy as sa\nsa.create_engine('mysql+mysqlconnector://h/d', connect_args={'connection_timeout': 5})",
 "import sqlalchemy as sa\nsa.create_engine('postgresql+psycopg2://h/d', connect_args=args)",
 "import sqlalchemy as sa\nsa.create_engine('postgresql+psycopg2://h/d', connect_args={**args})",
 "import sqlalchemy as sa\nsa.create_engine('postgresql+psycopg2://', creator=connect)",
 "import sqlalchemy as sa\nsa.create_engine('postgresql+psycopg2://h/d', **options)",
 "import sqlalchemy as sa\nsa.create_engine(URL, connect_args={'connect_timeout': 5})",
 "import sqlalchemy as sa\nsa.create_engine(URL, connect_args=args)",
 "import sqlalchemy as sa\nsa.create_engine()",
 "from sqlalchemy.ext.asyncio import create_async_engine\ncreate_async_engine('postgresql+asyncpg://h/d', connect_args={'command_timeout': 60})",
 "import redis\nredis.from_url(f'redis://{host}:{port}/0?socket_timeout={t}')",
 # the timeout is set after the call, before anything waits for the server
 "import socket\ns = socket.create_connection(a)\ns.settimeout(5)",
 "import socket\nwith socket.create_connection(a) as s:\n    s.settimeout(t)",
 "import socket\nfrom contextlib import closing\nwith closing(socket.create_connection(a)) as s: s.settimeout(5)",
 "import socket\nclass A:\n    def f(self):\n        self.s = socket.create_connection(a)\n        self.s.settimeout(5)",
 "import socket\nif x: s = socket.create_connection(a)\nelse: s = socket.socket()\ns.settimeout(5)",
 "import http.client\nc = http.client.HTTPConnection('h')\nc.timeout = 5",
 "import http.client\nc = http.client.HTTPConnection('h')\nc.debuglevel = 1\nc.timeout = 5",
 "import http.client\nc = http.client.HTTPConnection('h')\nc.timeout = 5\nc.request('GET', '/')",
 "import socket\nif x: s = socket.create_connection(a)\nelse: s = socket.create_connection(b)\ns.settimeout(5)",
 "import socket\ntry: s = socket.create_connection(a)\nexcept OSError: s = socket.create_connection(b)\ns.settimeout(5)",
 "import socket\ntry: s = socket.create_connection(a)\nexcept OSError: raise\nelse: s.settimeout(5)",
 "import socket\nfor a in b:\n    s = socket.create_connection(a)\n    s.settimeout(5)\n    s.recv(1)",
 "import socket\ns = socket.create_connection(a)\nwhile x: s = socket.create_connection(b)\ns.settimeout(5)",
 "import socket\nmatch x:\n    case 1: s = socket.create_connection(a)\n    case _: s = socket.create_connection(b)\ns.settimeout(5)",
 "import socket\ndef f():\n    global s\n    s = socket.create_connection(a)\n    s.settimeout(5)",
 "import httplib2\nh = httplib2.Http()\nh.timeout = 5",
 # only a check that the port is open: nothing is read
 "import socket\nsocket.create_connection(a).close()",
 "import socket\nsocket.create_connection(a)",
 "import socket\nwith socket.create_connection(a): ok = True",
 "import urllib.request\nurllib.request.build_opener()",
 "from urllib.request import build_opener\nbuild_opener().open(url, None, 5)",
 "from urllib.request import build_opener\no = build_opener()\no.open(url, timeout=5)",
 "import socket\nfrom urllib.request import urlretrieve\nsocket.setdefaulttimeout(5)\nurlretrieve(url)",
 "from mysql.connector.pooling import MySQLConnectionPool\nMySQLConnectionPool(host='h', connection_timeout=5)",
 "from mysql.connector.pooling import MySQLConnectionPool\nMySQLConnectionPool(**config)",
 # no network
 "from urllib.request import urlretrieve\nurlretrieve('file://' + path)",
 "from urllib.request import build_opener\nbuild_opener().open('file:///etc/hosts')",
 "from urllib.request import urlopen\nurlopen('file://' + path)",
 "from urllib.request import urlopen\nurlopen('file://%s' % path)",
 "from urllib.request import urlopen\nurlopen('file://{}'.format(path))",
 "from urllib.request import urlopen\nurlopen(url='file:///etc/hosts')",
 "from urllib.request import urlopen\nurlopen(path.as_uri())",
 # the timeout may be in the file that these name
 "import psycopg2\npsycopg2.connect(service='app')",
 "import psycopg2\npsycopg2.connect('service=app user=u')",
 "import sqlalchemy as sa\nsa.create_engine('mysql://h/d?read_default_file=~/.my.cnf')",
 "import sqlalchemy as sa\nsa.create_engine('mysql://h/d', connect_args={'read_default_file': '~/.my.cnf'})",
 "import sqlalchemy as sa\nsa.create_engine('mysql+mysqlconnector://h/d', connect_args={'option_files': '~/.my.cnf'})",
 "import sqlalchemy as sa\nsa.create_engine(URL, connect_args={'read_default_file': '~/.my.cnf'})",
 # by position, possible up to Python 3.11
 "import imaplib\nimaplib.IMAP4_SSL('h', 993, None, None, None, 5)",
 "import poplib\npoplib.POP3_SSL('h', 995, None, None, 5)",
 # pymongo ignores the case
 "from pymongo import MongoClient\nMongoClient('h', sockettimeoutms=5000)",
 # clients that connect later
 "import ftplib\nftplib.FTP()",
 "import ftplib\nftplib.FTP().connect('h', 21, 5)",
 "import ftplib\nftplib.FTP(timeout=5).connect('h')",
 "import ftplib\nftp = ftplib.FTP()\nftp.connect('h', **kw)",
 "import ftplib\nftp = ftplib.FTP()\nftp.timeout = 5\nftp.connect('h')",
 "import ftplib\nftp = ftplib.FTP(**kw)\nftp.connect('h')",
 "import smtplib\ns = smtplib.SMTP(timeout=5)\ns.connect('h')",
 "import smtplib\ns = smtplib.SMTP()\ns = other()\ns.connect('h')",
 "import smtplib\ns = smtplib.SMTP()\ns.quit()",
 "import smtplib\nif x:\n    s = smtplib.SMTP()\nelse:\n    s = smtplib.SMTP(timeout=5)\ns.connect('h')",
 "import smtplib, ftplib\nif x:\n    s = smtplib.SMTP()\nelse:\n    s = ftplib.FTP()\ns.connect('h')",
 "import smtplib\nif x:\n    s = smtplib.SMTP()\nelse:\n    s = other()\ns.connect('h')",
 "import ftplib\nclass A:\n    def f(self):\n        self.c = ftplib.FTP()\n        self.c = wrap(self.c)\n        self.c.connect('h')",
 "import ftplib\nclass A:\n    def f(self):\n        self.c = ftplib.FTP()\n        self.c.timeout = 5\n        self.c.connect('h')",
 "import ftplib\nclass A:\n    def f(self): self.c = ftplib.FTP()\n    def g(self): self.c.connect('h')",
 "import socket, ftplib\nsocket.setdefaulttimeout(5)\nftplib.FTP().connect('h')",
 "def f():\n    global x\n    x = x.connect()\n    x.connect()",
 "import a\na = a.b()\na = a.c()\na.connect()",
]
# a URL in a variable that can hold only that string
FOLLOWED = [
 ("import psycopg2\nURL = 'postgresql://h/db'\npsycopg2.connect(URL)", "TMO202"),
 ("import psycopg2\nURL = 'postgresql://h/db'\ndef f(): return psycopg2.connect(dsn=URL)", "TMO202"),
 ("import psycopg2\ndef f(): return psycopg2.connect(URL)\nURL = 'postgresql://h/db'", "TMO202"),
 ("import psycopg2\nURL: str = 'host=h connect_timeout=0'\npsycopg2.connect(URL)", "TMO202"),
 ("import pymongo\ndef f():\n    u = 'mongodb://h'\n    pymongo.MongoClient(u)", "TMO301"),
 ("import pymongo\nA = 'a'\npymongo.MongoClient([A, 'b'])", "TMO301"),
 ("import pymongo\ndef f():\n    u = 'mongodb://h'\n    def g(): return pymongo.MongoClient(u)", "TMO301"),
 ("import pymongo\nu = 'mongodb://h'\n[pymongo.MongoClient(u) for _ in x]", "TMO301"),
 ("import pymongo\nclass A:\n    u = 'mongodb://h'\n    c = pymongo.MongoClient(u)", "TMO301"),
 ("import redis\ndef f():\n    u = f'redis://{host}:{port}/0'\n    redis.from_url(u)", "TMO101"),
 ("import sqlalchemy as sa\nURL = 'mysql+pymysql://h/d'\nsa.create_engine(URL)", "TMO205"),
 # set in the same branch as the call, or in one around it
 ("import pymongo\nif __name__ == '__main__':\n    u = 'mongodb://h'\n    pymongo.MongoClient(u)", "TMO301"),
 ("import pymongo\ntry:\n    u = 'mongodb://h'\n    if x: pymongo.MongoClient(u)\nexcept E: pass", "TMO301"),
 # the same name somewhere else does not matter
 ("import pymongo\nu = 'mongodb://h'\ndef f(u): pass\ndef g(): u = 1\npymongo.MongoClient(u)", "TMO301"),
 ("import pymongo\nu = other()\ndef f():\n    u = 'mongodb://h'\n    pymongo.MongoClient(u)", "TMO301"),
 ("from x import *\nimport pymongo\nu = 'mongodb://h'\npymongo.MongoClient(u)", "TMO301"),
 ("import pymongo\nu = 'mongodb://h'\ndef f():\n    global u\n    pymongo.MongoClient(u)", "TMO301"),
 # dify's vector stores: an attribute, set in the same method
 ("import sqlalchemy as sa\nclass A:\n    def __init__(self, c):\n        self.u = f'postgresql+psycopg2://{c.user}:{c.pw}@{c.host}:{c.port}/{c.db}'\n        self.e = sa.create_engine(self.u)", "TMO205"),
]
FOLLOWED_GOOD = [
 "import psycopg2\nURL = 'postgresql://h/db?connect_timeout=5'\npsycopg2.connect(URL)",
 "import pymongo\ndef f():\n    u = 'mongodb://h/?timeoutMS=5000'\n    pymongo.MongoClient(u)",
 "import sqlalchemy as sa\nURL = 'sqlite://'\nsa.create_engine(URL)",
 "from urllib.request import urlopen\nu = 'file:///etc/hosts'\nurlopen(u)",
]
# it may hold something else, so there is only the optional TMO902
NOT_FOLLOWED = [
 "u = 'mongodb://h'\nu = other()\nMongoClient(u)",
 "u = 'mongodb://h'\nMongoClient(u)\nu = 'mongodb://b'",
 "u = 'mongodb://h'\nu += '/?timeoutMS=5'\nMongoClient(u)",
 "u = None\nu = 'mongodb://h'\nMongoClient(u)",
 "u = 'mongodb://h'\ndef f(): MongoClient(u)\nu = None",
 "if x: u = 'mongodb://h'\nMongoClient(u)",
 "if x: u = 'mongodb://h'\nelse: MongoClient(u)",
 "if x: u = 'mongodb://h'\ndef f(): MongoClient(u)",
 "def f():\n    if x: u = 'mongodb://h'\n    def g(): MongoClient(u)",
 "try: u = 'mongodb://h'\nexcept E: pass\nMongoClient(u)",
 "try: from cfg import u\nexcept ImportError: u = 'mongodb://h'\nMongoClient(u)",
 "for _ in x: u = 'mongodb://h'\nMongoClient(u)",
 "u = 'mongodb://h'\nfor u in x: MongoClient(u)",
 "u = 'mongodb://h'\nwith x as u: MongoClient(u)",
 "u = 'mongodb://h'\nif (u := x): MongoClient(u)",
 "u = 'mongodb://h'\nu, v = x\nMongoClient(u)",
 "u = 'mongodb://h'\ndel u\nMongoClient(u)",
 "u = 'mongodb://h'\ndef f(u): MongoClient(u)",
 "u = 'mongodb://h'\ndef f(u=u): MongoClient(u)",
 "def f(u='mongodb://h'): MongoClient(u)",
 "u = 'mongodb://h'\nlambda u: MongoClient(u)",
 "u = 'mongodb://h'\n[MongoClient(u) for u in x]",
 "from cfg import u\nMongoClient(u)",
 "u = 'mongodb://h'\nfrom cfg import *\nMongoClient(u)",
 "u = 'mongodb://h'\ndef f():\n    global u\n    u = x\nMongoClient(u)",
 "def f():\n    global u\n    u = 'mongodb://h'\n    MongoClient(u)",
 "def f():\n    u = 'mongodb://h'\n    def g():\n        nonlocal u\n        u = x\n    MongoClient(u)",
 "u = other()\nclass A:\n    c = MongoClient(u)\n    u = 'mongodb://h'",
 "class A:\n    u = 'mongodb://h'\n    def f(self): MongoClient(u)",
 "class A:\n    u = 'mongodb://h'\n    def f(self): MongoClient(self.u)",
 "class A:\n    def f(self): self.u = 'mongodb://h'\n    def g(self): MongoClient(self.u)",
 "class A:\n    def f(self):\n        self.u = 'mongodb://h'\n        self.g()\n        MongoClient(self.u)\n    def g(self): self.u = x",
 "class A:\n    def f(self):\n        self.u = 'mongodb://h'\n        self.g()\n        MongoClient(self.u)\n    def g(self): self.u += x",
 "class A:\n    def f(self):\n        if x: self.u = 'mongodb://h'\n        MongoClient(self.u)",
 "class A:\n    def f(self):\n        self.u = 'mongodb://h'\n        def g(self): MongoClient(self.u)",
 "o.u = 'mongodb://h'\no = other()\nMongoClient(o.u)",
 # a property may give back something else
 "class A:\n    @property\n    def u(self): return self._u\n    @u.setter\n    def u(self, v): self._u = v + x\n    def f(self):\n        self.u = 'mongodb://h'\n        MongoClient(self.u)",
 "u = 'mongodb://h' + options\nMongoClient(u)",
 "MongoClient(['a', u])\nu = 'b'",
]
@pytest.mark.parametrize("src,code", FOLLOWED)
def test_followed(src, code): assert codes(src) == [code]
@pytest.mark.parametrize("src", FOLLOWED_GOOD)
def test_followed_good(src): assert codes(src) == []
@pytest.mark.parametrize("src", NOT_FOLLOWED)
def test_not_followed(src): assert codes("from pymongo import MongoClient\n" + src) == ["TMO902"]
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
    ("setup.py", "from setuptools import setup\nsetup(install_requires=['redis>=5'])\n", (5,)),
    ("setup.py", "import setuptools\nneeds = ('flask', 'redis>=5')\nsetuptools.setup(install_requires=needs)\n", (5,)),
    ("setup.py", "setup(extras_require={'cache': ['redis>=5.1,<9'], 'x': x})\n", (5, 1)),
    ("setup.py", "setup(install_requires=\"\"\"\n  redis>=5\n\"\"\")\n", (5,)),
    ("setup.py", "setup(install_requires=read('redis==5'), name='redis==5')\n", None),
    ("setup.py", "setup(install_requires=[*common, 'redis'])\n", None),
    ("setup.py", "print 'python 2'\n", None),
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


@pytest.mark.parametrize("required,expected", [("redis>=8.2", (8, 2)), ("redis>=6", (6,)), ("redis", (5, 2)), ("flask", (5, 2))])
def test_required_version_goes_before_optional_ones(tmp_path, required, expected):
    # Seen in Prefect: it requires redis>=8.2.0, and its development group says redis>=5.2.1.
    (tmp_path / "pyproject.toml").write_text(
        f"[project]\nname='x'\ndependencies=['{required}']\n[dependency-groups]\ndev=['redis>=5.2']\n")
    (tmp_path / "requirements-dev.txt").write_text("redis>=5.3\n")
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


# SQLAlchemy 2.1 moved plain "postgresql://" from psycopg2 to psycopg, which gives up after 130 s
@pytest.mark.parametrize("version,expected", [((2, 0, 40), ["TMO205"]), ((1, 4), ["TMO205"]), ((2, 1), []), (None, [])])
def test_default_postgresql_driver(version, expected):
    tree = ast.parse("import sqlalchemy as sa\nsa.create_engine('postgresql://h/d')")
    assert [m.split()[0] for _, _, m in check(tree, {"sqlalchemy": version}.get)] == expected


@pytest.mark.parametrize("version", [(2, 0), None])
@pytest.mark.parametrize("url", ["'postgresql://h/d', connect_args={'connect_timeout': 5}", "'postgresql://h/d?connect_timeout=5'"])
def test_default_postgresql_driver_with_a_timeout(version, url):
    tree = ast.parse(f"import sqlalchemy as sa\nsa.create_engine({url})")
    assert not list(check(tree, {"sqlalchemy": version}.get))


@pytest.mark.parametrize("src,position", [
    ("import ftplib\nf = ftplib.FTP()\n\nf.connect('h')", (4, 0)),  # where it blocks
    ("import ftplib\nx = 1; ftplib.FTP().connect('h')", (2, 7)),
])
def test_position_of_a_late_connect(src, position):
    assert [(line, col) for line, col, _ in check(ast.parse(src), {}.get)] == [position]


@pytest.mark.parametrize("src,hint", [
    ("import redis\nredis.Redis()", "add socket_timeout=5"),
    ("import redis\nredis.Sentinel(s, sentinel_kwargs={})", 'add "socket_timeout": 5 to sentinel_kwargs'),
    ("import valkey\nvalkey.Valkey()", "add socket_timeout=5"),
    ("import asyncpg\nasyncpg.connect()", "add command_timeout=60"),
    ("import psycopg2\npsycopg2.connect()", "add connect_timeout=5"),
    ("import psycopg2\npsycopg2.connect(connect_timeout=0)", "use connect_timeout=5"),
    ("import psycopg2\npsycopg2.connect(connect_timeout=None)", "use connect_timeout=5"),
    ("import psycopg2\npsycopg2.connect(DSN)", "add connect_timeout=5"),
    ("import pymysql\npymysql.connect()", "add read_timeout=30"),
    ("import MySQLdb\nMySQLdb.connect()", "add connect_timeout=5, read_timeout=30"),
    ("import mysql.connector\nmysql.connector.connect()", "add connection_timeout=5"),
    ("import pymongo\npymongo.MongoClient()", "add timeoutMS=30000"),
    ("import pymemcache\npymemcache.Client('h')", "add timeout=5"),
    ("import aiohttp\naiohttp.ClientTimeout(connect=1)", "add total=60"),
    ("import imaplib\nimaplib.IMAP4('h')", "add timeout=30"),
    ("import ftplib\nftplib.FTP().connect('h')", "add timeout=30"),
    ("import urllib.request as r\nr.urlretrieve(u)", "add socket.setdefaulttimeout(30), or use urlopen with a timeout"),
    ("import smtplib\nsmtplib.SMTP().connect('h')", "use smtplib.SMTP(timeout=30)"),
    ("import sqlalchemy as s\ns.create_engine('mysql+pymysql://h/d')", 'add connect_args={"read_timeout": 30}'),
    ("import sqlalchemy as s\ns.create_engine('mysql+pymysql://h/d', connect_args={})", 'add "read_timeout": 30 to connect_args'),
])
def test_every_message_says_how_to_fix_it(src, hint):
    (_, _, message), = check(ast.parse(src), {"redis": (7,)}.get)
    assert message.endswith(f" (for example, {hint})")


def test_malformed_url_does_not_crash():
    assert codes("import redis\nredis.from_url('redis://[x')") == ["TMO902"]


def test_lock_entry_without_version(tmp_path):
    (tmp_path / "uv.lock").write_text('[[package]]\nname = "redis"\n')
    assert for_file(str(tmp_path / "a.py"), "redis") is None
