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
g=globals()[n](); next(g); t=time.time()
try: next(g); r="returned"
except StopIteration: r="returned"
except BaseException as e: r=type(e).__name__
print(f"{n}: {time.time()-t:.1f}s {r}",flush=True)
