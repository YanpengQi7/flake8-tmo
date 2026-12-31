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
def eng(url,**k):
    import sqlalchemy as s; s.create_engine(url,**k).connect()
def aeng(url,**k):
    from sqlalchemy.ext.asyncio import create_async_engine
    async def f():
        async with create_async_engine(url,**k).connect(): pass
    asyncio.run(f())
A=f"x:x@{H}:{P}/x"
def sa_psycopg2():
    eng(f"postgresql+psycopg2://{A}")
def sa_psycopg2_ca3():
    eng(f"postgresql+psycopg2://{A}",connect_args={"connect_timeout":3})
def sa_psycopg2_url3():
    eng(f"postgresql+psycopg2://{A}?connect_timeout=3")
def sa_psycopg2_ca0():
    eng(f"postgresql+psycopg2://{A}",connect_args={"connect_timeout":0})
def sa_mysqldb():
    eng(f"mysql+mysqldb://{A}")
def sa_mysqldb_ct3():
    eng(f"mysql+mysqldb://{A}",connect_args={"connect_timeout":3})
def sa_mysqldb_rt3():
    eng(f"mysql+mysqldb://{A}",connect_args={"read_timeout":3})
def sa_mysqldb_rt3_url():
    eng(f"mysql+mysqldb://{A}?read_timeout=3")
def sa_pymysql():
    eng(f"mysql+pymysql://{A}")
def sa_pymysql_ct3():
    eng(f"mysql+pymysql://{A}",connect_args={"connect_timeout":3})
def sa_pymysql_rt3():
    eng(f"mysql+pymysql://{A}",connect_args={"read_timeout":3})
def sa_pymysql_rt3_url():
    eng(f"mysql+pymysql://{A}?read_timeout=3")
def sa_mysqlconnector():
    eng(f"mysql+mysqlconnector://{A}")
def sa_mysqlconnector_ct3():
    eng(f"mysql+mysqlconnector://{A}",connect_args={"connection_timeout":3})
def sa_mysqlconnector_ct3_url():
    eng(f"mysql+mysqlconnector://{A}?connection_timeout=3")
def sa_mysqlconnector_ct3alias():
    eng(f"mysql+mysqlconnector://{A}",connect_args={"connect_timeout":3})
def sa_pg8000():
    eng(f"postgresql+pg8000://{A}")
def sa_pg8000_t3():
    eng(f"postgresql+pg8000://{A}",connect_args={"timeout":3})
def sa_asyncpg():
    aeng(f"postgresql+asyncpg://{A}")
def sa_asyncpg_cmd3():
    aeng(f"postgresql+asyncpg://{A}",connect_args={"command_timeout":3})
def sa_aiomysql():
    aeng(f"mysql+aiomysql://{A}")
def sa_aiomysql_ct3():
    aeng(f"mysql+aiomysql://{A}",connect_args={"connect_timeout":3})
def sa_asyncmy():
    aeng(f"mysql+asyncmy://{A}")
def sa_asyncmy_ct3():
    aeng(f"mysql+asyncmy://{A}",connect_args={"connect_timeout":3})
def sa_asyncmy_rt3():
    aeng(f"mysql+asyncmy://{A}",connect_args={"read_timeout":3})
def sa_psycopg3():
    eng(f"postgresql+psycopg://{A}")
def sa_psycopg3_ct3():
    eng(f"postgresql+psycopg://{A}",connect_args={"connect_timeout":3})
def mysqldb_both3():
    import MySQLdb; MySQLdb.connect(host=H,port=P,user="x",connect_timeout=3,read_timeout=3)
def asyncmy_connect():
    import asyncmy; asyncio.run(asyncmy.connect(host=H,port=P,user="x"))
def asyncmy_rt3():
    import asyncmy; asyncio.run(asyncmy.connect(host=H,port=P,user="x",read_timeout=3))
def asyncmy_pool():
    import asyncmy
    async def f(): await asyncmy.create_pool(host=H,port=P,user="x")
    asyncio.run(f())
def psycopg3_ct0():
    import psycopg; psycopg.connect(host=H,port=P,user="x",dbname="x",connect_timeout=0)
def psycopg3_async():
    import psycopg; asyncio.run(psycopg.AsyncConnection.connect(host=H,port=P,user="x",dbname="x"))
def mysqldb():
    import MySQLdb; MySQLdb.connect(host=H,port=P,user="x")
def mysqldb_ct3():
    import MySQLdb; MySQLdb.connect(host=H,port=P,user="x",connect_timeout=3)
def mysqldb_ct0():
    import MySQLdb; MySQLdb.connect(host=H,port=P,user="x",connect_timeout=0)
def mysqldb_rt3():
    import MySQLdb; MySQLdb.connect(host=H,port=P,user="x",read_timeout=3)
def aiomysql_pool():
    import aiomysql
    async def f(): await aiomysql.create_pool(host=H,port=P,user="x")
    asyncio.run(f())
def valkey_from_url_t2():
    import valkey; valkey.from_url(f"valkey://{H}:{P}/0?socket_timeout=2").ping()
def valkey_pool():
    import valkey; valkey.Valkey(connection_pool=valkey.ConnectionPool(host=H,port=P)).ping()
def valkey_cluster():
    from valkey.cluster import ValkeyCluster; ValkeyCluster(host=H,port=P)
def valkey_cluster_t2():
    from valkey.cluster import ValkeyCluster; ValkeyCluster(host=H,port=P,socket_timeout=2)
def valkey_cluster_async():
    from valkey.asyncio.cluster import ValkeyCluster
    async def f(): await ValkeyCluster(host=H,port=P).initialize()
    asyncio.run(f())
def valkey_cluster_from_url():
    from valkey.cluster import ValkeyCluster; ValkeyCluster.from_url(f"valkey://{H}:{P}")
def valkey_cluster_url_t2():
    from valkey.cluster import ValkeyCluster; ValkeyCluster(url=f"valkey://{H}:{P}?socket_timeout=2")
def valkey_sentinel():
    from valkey.sentinel import Sentinel; Sentinel([(H,P)]).discover_master("m")
def valkey_sentinel_t2():
    from valkey.sentinel import Sentinel; Sentinel([(H,P)],socket_timeout=2).discover_master("m")
def valkey_sentinel_kw():
    from valkey.sentinel import Sentinel; Sentinel([(H,P)],socket_timeout=2,sentinel_kwargs={"password":"x"}).discover_master("m")
def valkey_sentinel_async():
    from valkey.asyncio.sentinel import Sentinel
    asyncio.run(Sentinel([(H,P)]).discover_master("m"))
def urlopen():
    from urllib.request import urlopen; urlopen(f"http://{H}:{P}/")
def urlopen_t2():
    from urllib.request import urlopen; urlopen(f"http://{H}:{P}/",timeout=2)
def urlopen_t0():
    from urllib.request import urlopen; urlopen(f"http://{H}:{P}/",timeout=0)
def urlopen_https():
    from urllib.request import urlopen; urlopen(f"https://{H}:{P}/")
def urlretrieve():
    from urllib.request import urlretrieve; urlretrieve(f"http://{H}:{P}/")
def opener():
    from urllib.request import build_opener; build_opener().open(f"http://{H}:{P}/")
def paramiko_connect():
    import paramiko; c=paramiko.SSHClient(); c.set_missing_host_key_policy(paramiko.AutoAddPolicy()); c.connect(H,P,username="x",password="x")
def ftp_connect_t2():
    import ftplib; ftplib.FTP().connect(H,P,timeout=2)
def ftp_ctor_t2():
    import ftplib; ftplib.FTP(timeout=2).connect(H,P)
def ftptls_connect():
    import ftplib; ftplib.FTP_TLS().connect(H,P)
def smtp_connect():
    import smtplib; smtplib.SMTP().connect(H,P)
def smtp_ctor_t2():
    import smtplib; smtplib.SMTP(timeout=2).connect(H,P)
def smtpssl_connect():
    import smtplib; smtplib.SMTP_SSL().connect(H,P)
def lmtp_connect():
    import smtplib; smtplib.LMTP().connect(H,P)
def urllib3_hostpool():
    import urllib3; urllib3.HTTPConnectionPool(H,P).request("GET","/")
def urllib3_pm_t2():
    import urllib3; urllib3.PoolManager(timeout=2,retries=False).request("GET",U)
def urllib3_request_t2():
    import urllib3; urllib3.request("GET",U,timeout=2,retries=False)
def urllib3_T_total():
    import urllib3; urllib3.request("GET",U,timeout=urllib3.Timeout(total=2),retries=False)
def urlretrieve():
    from urllib.request import urlretrieve; urlretrieve(U)
def urlretrieve_socket_default_t2():
    import socket; from urllib.request import urlretrieve; socket.setdefaulttimeout(2); urlretrieve(U)
def urllib_opener():
    from urllib.request import build_opener; build_opener().open(U)
def urllib_opener_t2():
    from urllib.request import build_opener; build_opener().open(U,timeout=2)
def mysql_connector_pool():
    from mysql.connector.pooling import MySQLConnectionPool; MySQLConnectionPool(pool_size=1,host=H,port=P,user="x",password="x")
def mysql_connector_pool_t3():
    from mysql.connector.pooling import MySQLConnectionPool; MySQLConnectionPool(pool_size=1,host=H,port=P,user="x",password="x",connection_timeout=3)
def socket_settimeout_t2():
    import socket; s=socket.create_connection((H,P)); s.settimeout(2); s.recv(1)
def http_client_attribute_t2():
    import http.client; c=http.client.HTTPConnection(H,P); c.timeout=2; c.request("GET","/"); c.getresponse()
def httplib2_attribute_t2():
    import httplib2; h=httplib2.Http(); h.timeout=2; h.request(U)
def socket_full_backlog():
    # connecting itself gets no answer here, like behind a firewall that drops packets
    import socket; q=socket.create_server((H,0),backlog=0); a=q.getsockname(); keep=[socket.socket() for _ in range(3)]
    for s in keep: s.setblocking(False); s.connect_ex(a)
    time.sleep(1); socket.create_connection(a)
def websocket_client():
    import websocket; websocket.create_connection(f"ws://{H}:{P}/")
def websocket_client_t2():
    import websocket; websocket.create_connection(f"ws://{H}:{P}/",timeout=2)
def websocket_client_t0():
    import websocket; websocket.create_connection(f"ws://{H}:{P}/",timeout=0)
def httplib2_default():
    import httplib2; httplib2.Http().request(U)
def httplib2_t2():
    import httplib2; httplib2.Http(timeout=2).request(U)
def ldap(server={},conn={}):
    import ldap3; ldap3.Connection(ldap3.Server(H,P,get_info=ldap3.NONE,**server),**conn).bind()
def ldap3_default():
    ldap()
def ldap3_connect_t2():
    ldap(server={"connect_timeout":2})
def ldap3_receive_t2():
    ldap(conn={"receive_timeout":2})
def pymssql_default():
    import pymssql; pymssql.connect(H,"x","x","x",port=P)
def pymssql_t2():
    import pymssql; pymssql.connect(H,"x","x","x",port=P,timeout=2)
def pymssql_login_t2():
    import pymssql; pymssql.connect(H,"x","x","x",port=P,login_timeout=2)
def pika_default():
    import pika; pika.BlockingConnection(pika.ConnectionParameters(H,P))
def kafka_default():
    import kafka; kafka.KafkaProducer(bootstrap_servers=f"{H}:{P}").partitions_for("t")
def oracledb_default():
    import oracledb; oracledb.connect(user="x",password="x",dsn=f"{H}:{P}/x")
def influxdb_default():
    import influxdb; influxdb.InfluxDBClient(H,P).ping()
def influxdb_query():
    import influxdb; influxdb.InfluxDBClient(H,P).query("x")
def influxdb_t2():
    import influxdb; influxdb.InfluxDBClient(H,P,timeout=2).query("x")
def influxdb_t2_retries0():
    import influxdb; influxdb.InfluxDBClient(H,P,timeout=2,retries=0).query("x")
def influxdb_dsn():
    import influxdb; influxdb.InfluxDBClient.from_dsn(f"influxdb://{H}:{P}/x").query("x")
def influxdb_dsn_t2():
    import influxdb; influxdb.InfluxDBClient.from_dsn(f"influxdb://{H}:{P}/x",timeout=2).query("x")
def influxdb_df():
    import influxdb; influxdb.DataFrameClient(H,P).query("x")
def influxdb_df_t2():
    import influxdb; influxdb.DataFrameClient(H,P,timeout=2).query("x")
def oracledb_tcp_t2():
    import oracledb; oracledb.connect(user="x",password="x",dsn=f"{H}:{P}/x",tcp_connect_timeout=2)
def oracledb_retry0():
    import oracledb; oracledb.connect(user="x",password="x",dsn=f"{H}:{P}/x",tcp_connect_timeout=2,retry_count=0,expire_time=1)
def oracledb_socket_default_t2():
    import oracledb,socket; socket.setdefaulttimeout(2); oracledb.connect(user="x",password="x",dsn=f"{H}:{P}/x",tcp_connect_timeout=2)
def oracledb_pool_t2():
    import oracledb; oracledb.create_pool(user="x",password="x",dsn=f"{H}:{P}/x",min=1,max=1,tcp_connect_timeout=2,getmode=oracledb.POOL_GETMODE_TIMEDWAIT,wait_timeout=2000).acquire()
def oracledb_async_tcp_t2():
    import oracledb; asyncio.run(oracledb.connect_async(user="x",password="x",dsn=f"{H}:{P}/x",tcp_connect_timeout=2))
def oracledb_async_timeout():
    import oracledb
    async def f():
        async with asyncio.timeout(2): await oracledb.connect_async(user="x",password="x",dsn=f"{H}:{P}/x")
    asyncio.run(f())
def k8s(**k):
    import kubernetes as x; c=x.client.Configuration(); c.host=U[:-1]; return x.client.CoreV1Api(x.client.ApiClient(c)).list_namespace(**k)
def kubernetes_t2():
    k8s(_request_timeout=2)
def kubernetes_connect_only():
    k8s(_request_timeout=(2,None))
def kubernetes_server_side_t2():
    k8s(timeout_seconds=2)
def kubernetes_watch():
    import kubernetes as x; c=x.client.Configuration(); c.host=U[:-1]
    for _ in x.watch.Watch().stream(x.client.CoreV1Api(x.client.ApiClient(c)).list_namespace,timeout_seconds=2): pass
def kubernetes_pool_t2():
    import kubernetes as x; c=x.client.Configuration(); c.host=U[:-1]; a=x.client.ApiClient(c)
    a.rest_client.pool_manager.connection_pool_kw["timeout"]=2; x.client.CoreV1Api(a).list_namespace()
def clickhouse_driver():
    import clickhouse_driver; clickhouse_driver.Client(H,port=P).execute("SELECT 1")
def neo4j_default():
    import neo4j; neo4j.GraphDatabase.driver(f"bolt://{H}:{P}",auth=("x","x")).verify_connectivity()
def kubernetes_default():
    import kubernetes as k; c=k.client.Configuration(); c.host=U[:-1]; k.client.CoreV1Api(k.client.ApiClient(c)).list_namespace()
def docker_default():
    import docker; docker.DockerClient(base_url=f"tcp://{H}:{P}",version="1.41").ping()
def pyhive_default():
    from pyhive import hive; hive.connect(host=H,port=P,username="x")
def pyhive_socket_default_t2():
    import socket; socket.setdefaulttimeout(2)
    from pyhive import hive; hive.connect(host=H,port=P,username="x")
def pyhive_transport_t2():
    from pyhive import hive
    from thrift.transport import TSocket,TTransport
    s=TSocket.TSocket(H,P); s.setTimeout(2000); hive.connect(thrift_transport=TTransport.TBufferedTransport(s),username="x")
def pinotdb_default():
    from pinotdb import connect; connect(host=H,port=P,path="/query/sql",scheme="http").cursor().execute("select 1")
def pinotdb_t2():
    from pinotdb import connect; connect(host=H,port=P,path="/query/sql",scheme="http",timeout=2).cursor().execute("select 1")
def trino_default():
    import trino; trino.dbapi.connect(host=H,port=P,user="x").cursor().execute("select 1")
def trino_t2():
    import trino; trino.dbapi.connect(host=H,port=P,user="x",request_timeout=2).cursor().execute("select 1")
def presto_default():
    import prestodb; prestodb.dbapi.connect(host=H,port=P,user="x").cursor().execute("select 1")
def iris_default():
    import iris; iris.connect(hostname=H,port=P,namespace="x",username="x",password="x")
def influxdb_client_default():
    import influxdb_client; influxdb_client.InfluxDBClient(url=U,token="x",org="x").query_api().query("x")
def vertica_default():
    import vertica_python; vertica_python.connect(host=H,port=P,user="x",password="x",database="x")
def vertica_t2():
    import vertica_python; vertica_python.connect(host=H,port=P,user="x",password="x",database="x",connection_timeout=2)
def redshift_default():
    import redshift_connector; redshift_connector.connect(host=H,port=P,user="x",password="x",database="x")
def redshift_t2():
    import redshift_connector; redshift_connector.connect(host=H,port=P,user="x",password="x",database="x",timeout=2)
def impala_default():
    from impala.dbapi import connect; connect(host=H,port=P).cursor()
def impala_t2():
    from impala.dbapi import connect; connect(host=H,port=P,timeout=2).cursor()
def aiosmtplib_default():
    import aiosmtplib; asyncio.run(aiosmtplib.SMTP(hostname=H,port=P).connect())
def teradata_default():
    import teradatasql; teradatasql.connect(host=H,dbs_port=str(P),user="x",password="x")
def teradata_t2():
    import teradatasql; teradatasql.connect(host=H,dbs_port=str(P),user="x",password="x",connect_timeout="2000")
def ibm_db_default():
    import ibm_db; ibm_db.connect(f"DATABASE=x;HOSTNAME={H};PORT={P};PROTOCOL=TCPIP;UID=x;PWD=x;","","")
def ibm_db_t2():
    import ibm_db; ibm_db.connect(f"DATABASE=x;HOSTNAME={H};PORT={P};PROTOCOL=TCPIP;UID=x;PWD=x;ConnectTimeout=2;","","")
def exasol_default():
    import pyexasol; pyexasol.connect(dsn=f"{H}:{P}",user="x",password="x")
def open_connection():
    async def f():
        r,w=await asyncio.open_connection(H,P); await r.read(1)
    asyncio.run(f())
def open_connection_wait_for():
    async def f():
        r,w=await asyncio.open_connection(H,P); await asyncio.wait_for(r.read(1),2)
    asyncio.run(f())
def pinotdb_t0():
    from pinotdb import connect; connect(host=H,port=P,path="/query/sql",scheme="http",timeout=0).cursor().execute("select 1")
async def pinot_async(**k):
    from pinotdb import connect_async; await connect_async(host=H,port=P,path="/query/sql",scheme="http",**k).cursor().execute("select 1")
def pinotdb_async():
    asyncio.run(pinot_async())
def pinotdb_async_t2():
    asyncio.run(pinot_async(timeout=2))
def xmlrpc_default():
    import xmlrpc.client as x; x.ServerProxy(U).ping()
def xmlrpc_socket_default_t2():
    import socket,xmlrpc.client as x; socket.setdefaulttimeout(2); x.ServerProxy(U).ping()
def xmlrpc_transport_t2():
    import xmlrpc.client as x
    class T(x.Transport):
        def make_connection(self,host): c=super().make_connection(host); c.timeout=2; return c
    x.ServerProxy(U,transport=T()).ping()
n=sys.argv[1]; t=time.time()
try: globals()[n](); r="returned"
except BaseException as e: r=type(e).__name__
print(f"{n}: {time.time()-t:.1f}s {r}",flush=True)
