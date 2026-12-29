"""One client call against a server that accepts connections and never answers."""
import sys,time,asyncio
H,P="127.0.0.1",7999
U=f"http://{H}:{P}/"
def redis_default():
    import redis; redis.Redis(H,P).ping()
def redis_none():
    import redis; redis.Redis(H,P,socket_timeout=None,socket_connect_timeout=None).ping()
def redis_t2():
    import redis; redis.Redis(H,P,socket_timeout=2).ping()
def redis_from_url():
    import redis; redis.from_url(f"redis://{H}:{P}/0").ping()
def redis_from_url_q():
    import redis; redis.from_url(f"redis://{H}:{P}/0?socket_timeout=2").ping()
def redis_pool():
    import redis; redis.Redis(connection_pool=redis.ConnectionPool(host=H,port=P)).ping()
def redis_async():
    import redis.asyncio as r; asyncio.run(r.Redis(host=H,port=P).ping())
def redis_cluster():
    from redis.cluster import RedisCluster; RedisCluster(host=H,port=P)
def redis_cluster_t2():
    from redis.cluster import RedisCluster; RedisCluster(host=H,port=P,socket_timeout=2)
def redis_cluster_async():
    from redis.asyncio.cluster import RedisCluster
    async def f(): await RedisCluster(host=H,port=P).initialize()
    asyncio.run(f())
def redis_sentinel():
    from redis.sentinel import Sentinel; Sentinel([(H,P)]).discover_master("m")
def redis_sentinel_t2():
    from redis.sentinel import Sentinel; Sentinel([(H,P)],socket_timeout=2).discover_master("m")
def redis_sentinel_kwargs_no_timeout():
    from redis.sentinel import Sentinel; Sentinel([(H,P)],socket_timeout=2,sentinel_kwargs={"password":"x"}).discover_master("m")
def valkey_default():
    import valkey; valkey.Valkey(H,P).ping()
def valkey_from_url():
    import valkey; valkey.from_url(f"valkey://{H}:{P}/0").ping()
def valkey_async():
    import valkey.asyncio as r; asyncio.run(r.Valkey(host=H,port=P).ping())
def psycopg2_default():
    import psycopg2; psycopg2.connect(host=H,port=P,user="x",dbname="x")
def psycopg2_t3():
    import psycopg2; psycopg2.connect(host=H,port=P,user="x",dbname="x",connect_timeout=3)
def psycopg2_t0():
    import psycopg2; psycopg2.connect(host=H,port=P,user="x",dbname="x",connect_timeout=0)
def psycopg2_dsn_t0():
    import psycopg2; psycopg2.connect(f"host={H} port={P} user=x dbname=x connect_timeout=0")
def psycopg2_pool():
    from psycopg2.pool import SimpleConnectionPool; SimpleConnectionPool(1,2,host=H,port=P,user="x",dbname="x")
def psycopg2_pool_t3():
    from psycopg2.pool import SimpleConnectionPool; SimpleConnectionPool(1,2,host=H,port=P,user="x",dbname="x",connect_timeout=3)
def psycopg3_default():
    import psycopg; psycopg.connect(host=H,port=P,user="x",dbname="x")
def asyncpg_default():
    import asyncpg; asyncio.run(asyncpg.connect(host=H,port=P,user="x",database="x",ssl=False))
def pymysql_default():
    import pymysql; pymysql.connect(host=H,port=P,user="x")
def pymysql_t3():
    import pymysql; pymysql.connect(host=H,port=P,user="x",read_timeout=3)
def aiomysql_default():
    import aiomysql; asyncio.run(aiomysql.connect(host=H,port=P,user="x"))
def aiomysql_t3():
    import aiomysql; asyncio.run(aiomysql.connect(host=H,port=P,user="x",connect_timeout=3))
def mysqlconn_default():
    import mysql.connector as m; m.connect(host=H,port=P,user="x",use_pure=True)
def mysqlconn_t3():
    import mysql.connector as m; m.connect(host=H,port=P,user="x",use_pure=True,connection_timeout=3)
def pymemcache_default():
    from pymemcache.client.base import Client; Client((H,P)).get("a")
def pymemcache_ct_only():
    from pymemcache.client.base import Client; Client((H,P),connect_timeout=2).get("a")
def pymemcache_t2():
    from pymemcache.client.base import Client; Client((H,P),timeout=2).get("a")
def pymongo_default():
    from pymongo import MongoClient; MongoClient(H,P).admin.command("ping")
def urllib3_pm():
    import urllib3; urllib3.PoolManager().request("GET",f"http://{H}:{P}/")
def urllib3_request():
    import urllib3; urllib3.request("GET",f"http://{H}:{P}/")
def mysql_cext_default():
    import mysql.connector as m; m.connect(host=H,port=P,user="x")
def aio(t=None,**k):
    import aiohttp
    async def f():
        async with aiohttp.ClientSession(**({} if t is None else {"timeout":t})) as s: await s.get(U)
    asyncio.run(f())
def aiohttp_CT_connect():
    import aiohttp; aio(aiohttp.ClientTimeout(connect=2))
def aiohttp_CT_empty():
    import aiohttp; aio(aiohttp.ClientTimeout())
def aiohttp_CT_zero():
    import aiohttp; aio(aiohttp.ClientTimeout(total=0))
def aiohttp_CT_sockread():
    import aiohttp; aio(aiohttp.ClientTimeout(sock_read=2))
def urllib3_T_connect():
    import urllib3; urllib3.request("GET",U,timeout=urllib3.Timeout(connect=2),retries=False)
def smtp():
    import smtplib; smtplib.SMTP(H,P)
def httpclient():
    import http.client; c=http.client.HTTPConnection(H,P); c.request("GET","/"); c.getresponse()
def ftp():
    import ftplib; ftplib.FTP().connect(H,P)
def imap():
    import imaplib; imaplib.IMAP4(H,P)
def createconn():
    import socket; socket.create_connection((H,P)).recv(1)
n=sys.argv[1]; t=time.time()
try: globals()[n](); r="returned"
except BaseException as e: r=type(e).__name__
print(f"{n}: {time.time()-t:.1f}s {r}",flush=True)
