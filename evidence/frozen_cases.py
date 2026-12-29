"""Connect to a real server, freeze it with SIGSTOP, then make one call."""
import sys,time,asyncio,pathlib
FLAGS=pathlib.Path(sys.argv[2])
PG=dict(host="127.0.0.1",port=7432,user="postgres")
n=sys.argv[1]
def wait():
    (FLAGS/f"ready.{n}").touch()
    while not (FLAGS/"frozen").exists(): time.sleep(.05)
def psy2_ct():
    import psycopg2; c=psycopg2.connect(dbname="postgres",connect_timeout=3,options="-c statement_timeout=2000",**PG).cursor(); wait(); yield; c.execute("select 1")
def psy3_ct():
    import psycopg; c=psycopg.connect(dbname="postgres",connect_timeout=3,options="-c statement_timeout=2000",**PG); wait(); yield; c.execute("select 1")
def psy2_tcp():
    import psycopg2; c=psycopg2.connect(dbname="postgres",connect_timeout=3,tcp_user_timeout=3000,keepalives_idle=1,keepalives_interval=1,keepalives_count=2,**PG).cursor(); wait(); yield; c.execute("select 1")
def _apg(**k):
    import asyncpg
    loop=asyncio.new_event_loop(); c=loop.run_until_complete(asyncpg.connect(database="postgres",**PG,**k)); wait(); yield; loop.run_until_complete(c.fetch("select 1"))
def apg_default(): yield from _apg()
def apg_connect_only(): yield from _apg(timeout=3)
def apg_cmd3(): yield from _apg(command_timeout=3)
def _r(**k):
    import redis; r=redis.Redis("127.0.0.1",7379,**k); r.ping(); wait(); yield; r.get("a")
def redis_default(): yield from _r()
def redis_connect_only(): yield from _r(socket_connect_timeout=2)
def redis_t2(): yield from _r(socket_timeout=2)
def redis_ps():
    import redis; r=redis.Redis("127.0.0.1",7379); p=r.pubsub(); p.subscribe("a"); wait(); yield
    for m in p.listen():
        pass
def _m(**k):
    from pymongo import MongoClient; c=MongoClient("127.0.0.1",7017,**k); wait(); yield; c.db.c.find_one({})
def mongo_default(): yield from _m()
def mongo_connect_only(): yield from _m(connectTimeoutMS=2000,serverSelectionTimeoutMS=2000)
def mongo_sock3(): yield from _m(socketTimeoutMS=3000)
def mongo_sock0(): yield from _m(socketTimeoutMS=0)
def mongo_t0(): yield from _m(timeoutMS=0)
def mongo_t3(): yield from _m(timeoutMS=3000)
MY=dict(host="127.0.0.1",port=7306,user="root")
def _q(connect,**k):
    db=connect(**MY,**k); c=db.cursor(); c.execute("select 1"); c.fetchall(); wait(); yield; c.execute("select 1"); c.fetchall()
def _aq(connect,**k):
    loop=asyncio.new_event_loop(); c=loop.run_until_complete(connect(**MY,**k)); wait(); yield
    async def f():
        async with c.cursor() as cur: await cur.execute("select 1")
    loop.run_until_complete(f())
def mysqldb_default():
    import MySQLdb; yield from _q(MySQLdb.connect)
def mysqldb_ct3():
    import MySQLdb; yield from _q(MySQLdb.connect,connect_timeout=3)
def mysqldb_rt3():
    import MySQLdb; yield from _q(MySQLdb.connect,read_timeout=3)
def pymysql_default():
    import pymysql; yield from _q(pymysql.connect)
def pymysql_rt3():
    import pymysql; yield from _q(pymysql.connect,read_timeout=3)
def mysqlconn_default():
    import mysql.connector as m; yield from _q(m.connect,use_pure=True)
def mysqlconn_t3():
    import mysql.connector as m; yield from _q(m.connect,use_pure=True,connection_timeout=3)
def mysqlconn_rt3():
    import mysql.connector as m; yield from _q(m.connect,use_pure=True,read_timeout=3)
def aiomysql_default():
    import aiomysql; yield from _aq(aiomysql.connect)
def aiomysql_ct3():
    import aiomysql; yield from _aq(aiomysql.connect,connect_timeout=3)
def asyncmy_default():
    import asyncmy; yield from _aq(asyncmy.connect)
def asyncmy_rt3():
    import asyncmy; yield from _aq(asyncmy.connect,read_timeout=3)
def _sa(url,**k):
    import sqlalchemy as s; c=s.create_engine(url,**k).connect(); c.execute(s.text("select 1")); wait(); yield; c.execute(s.text("select 1"))
def _asa(url,**k):
    import sqlalchemy as s; from sqlalchemy.ext.asyncio import create_async_engine
    loop=asyncio.new_event_loop(); q=s.text("select 1")
    async def f(): c=await create_async_engine(url,**k).connect(); await c.execute(q); return c
    c=loop.run_until_complete(f()); wait(); yield; loop.run_until_complete(c.execute(q))
PGU="postgres@127.0.0.1:7432/postgres"; MYU="root@127.0.0.1:7306/mysql"
def sa_psycopg2_ct3(): yield from _sa(f"postgresql+psycopg2://{PGU}",connect_args={"connect_timeout":3})
def sa_asyncpg_default(): yield from _asa(f"postgresql+asyncpg://{PGU}")
def sa_asyncpg_cmd3(): yield from _asa(f"postgresql+asyncpg://{PGU}",connect_args={"command_timeout":3})
def sa_asyncpg_cmd3_url(): yield from _asa(f"postgresql+asyncpg://{PGU}?command_timeout=3")
def sa_mysqldb_default(): yield from _sa(f"mysql+mysqldb://{MYU}")
def sa_mysqldb_ct3(): yield from _sa(f"mysql+mysqldb://{MYU}",connect_args={"connect_timeout":3})
def sa_mysqldb_rt3(): yield from _sa(f"mysql+mysqldb://{MYU}",connect_args={"read_timeout":3})
def sa_mysqldb_rt3_url(): yield from _sa(f"mysql+mysqldb://{MYU}?read_timeout=3")
def sa_pymysql_default(): yield from _sa(f"mysql+pymysql://{MYU}")
def sa_pymysql_rt3(): yield from _sa(f"mysql+pymysql://{MYU}",connect_args={"read_timeout":3})
def sa_mysqlconn_default(): yield from _sa(f"mysql+mysqlconnector://{MYU}")
def sa_mysqlconn_t3(): yield from _sa(f"mysql+mysqlconnector://{MYU}",connect_args={"connection_timeout":3})
def sa_mysqlconn_rt3(): yield from _sa(f"mysql+mysqlconnector://{MYU}",connect_args={"read_timeout":3})
def sa_asyncmy_default(): yield from _asa(f"mysql+asyncmy://{MYU}")
def sa_asyncmy_rt3(): yield from _asa(f"mysql+asyncmy://{MYU}",connect_args={"read_timeout":3})
def pg8000_default():
    import pg8000.dbapi as p; c=p.connect(database="postgres",**PG).cursor(); wait(); yield; c.execute("select 1")
def pg8000_t3():
    import pg8000.dbapi as p; c=p.connect(database="postgres",timeout=3,**PG).cursor(); wait(); yield; c.execute("select 1")
g=globals()[n](); next(g); t=time.time()
try: next(g); r="returned"
except StopIteration: r="returned"
except BaseException as e: r=type(e).__name__
print(f"{n}: {time.time()-t:.1f}s {r}",flush=True)
