# Comparison with other linters

Which calls without a timeout does each tool report? I ran all of them on one file on
December 31, 2026, with Python 3.14 on Linux.

| Call | ruff 0.17.8 `S113` | bandit 1.9.4 `B113` | pylint 4.2.1 `missing-timeout` | flake8-timeout 2.0.0 | precli 0.8.6 | flake8-tmo 0.6.1 |
|---|---|---|---|---|---|---|
| `requests.get` | yes | yes | yes | yes | no | no, use one of the others |
| `urllib.request.urlopen` | no | no | no | yes | no | yes |
| `smtplib.SMTP` | no | no | no | no | yes | yes |
| `ftplib.FTP` | no | no | no | no | yes | yes |
| `imaplib.IMAP4`, `poplib.POP3` | no | no | no | no | yes | yes |
| `socket.create_connection`, then `recv` | no | no | no | no | yes | yes |
| `http.client.HTTPConnection` | no | no | no | no | no | yes |
| `httplib2.Http`, `urllib3.PoolManager` | no | no | no | no | no | yes |
| `redis.Redis` with redis-py below 8 | no | no | no | no | no | yes |
| `psycopg2`, `asyncpg`, `pymongo`, `pymysql` | no | no | no | no | no | yes |
| SQLAlchemy `create_engine` | no | no | no | no | no | yes |

- ruff does not turn on `S113` by default.
- pylint found the `requests.get` call only with `requests` installed next to it.
- precli looks for many other security problems too. Its timeout rules are for modules of the
  standard library.
- pylint and flake8-timeout can be given more functions (`--timeout-methods`,
  `--timeout-extend-funcs`), but they look for an argument named `timeout`. Database clients
  use other names, so `redis.Redis(host="x", socket_timeout=3)` is then reported as well.

## The file

`calls.py`, next to a `requirements.txt` with the line `redis<8`:

```python
import ftplib
import http.client
import imaplib
import poplib
import smtplib
import socket
import urllib.request

import asyncpg
import httplib2
import psycopg2
import pymongo
import pymysql
import redis
import requests
import urllib3
from sqlalchemy import create_engine

requests.get("https://example.com")
urllib.request.urlopen("https://example.com")
smtplib.SMTP("mail.internal")
ftplib.FTP("ftp.internal")
imaplib.IMAP4("mail.internal")
poplib.POP3("mail.internal")
socket.create_connection(("db.internal", 80)).recv(1)
http.client.HTTPConnection("example.com")
httplib2.Http()
urllib3.PoolManager()
redis.Redis(host="db.internal")
psycopg2.connect(host="db.internal")
asyncpg.connect("postgresql://db.internal/app")
pymongo.MongoClient("mongodb://db.internal")
pymysql.connect(host="db.internal")
create_engine("postgresql+psycopg2://db.internal/app")
```

## The commands

```console
ruff check --isolated --select S113 calls.py
bandit -t B113 calls.py
pylint --disable=all --enable=missing-timeout calls.py
flake8 --isolated --select=TIM calls.py    # flake8-timeout
precli calls.py
flake8-tmo calls.py
```
