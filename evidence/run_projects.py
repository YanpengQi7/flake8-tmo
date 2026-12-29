"""Call real projects' own code against a server that accepts connections and never answers.

usage: python run_projects.py   (needs uv, which installs each project in its own environment)

For each case it prints the line of the project that is still waiting after LIMIT seconds.
"""
import re
import socket
import subprocess
import sys
import threading

LIMIT = 120
AIRFLOW = """
import ftplib, imaplib
from types import SimpleNamespace
from airflow.providers.{module} import {hook} as Hook
# Only for the calls without a port: use the test server as the default one.
imaplib.IMAP4.__init__.__defaults__ = ("", PORT, *imaplib.IMAP4.__init__.__defaults__[2:])
imaplib.IMAP4_SSL.__init__.__defaults__ = ("", PORT, *imaplib.IMAP4_SSL.__init__.__defaults__[2:])
hook = Hook()
hook.get_connection = lambda _: SimpleNamespace(
    host="127.0.0.1", port={port}, login="u", password="p", extra_dejson={extra})
hook.get_conn()"""


def airflow(kind, hook, extra, port="PORT"):
    code = AIRFLOW.format(module=f"{kind}.hooks.{kind}", hook=hook, extra=extra, port=port)
    return [f"apache-airflow-providers-{kind}"], f"providers/{kind}/hooks/{kind}.py", code


CASES = {
    "airflow (FTP)": airflow("ftp", "FTPHook", {}),
    "airflow (FTPS)": airflow("ftp", "FTPSHook", {}),
    "airflow (FTPS, encoding)": airflow("ftp", "FTPSHook", {"encoding": "utf-8"}),
    "airflow (IMAP over SSL)": airflow("imap", "ImapHook", {}),
    "airflow (IMAP over SSL, default port)": airflow("imap", "ImapHook", {}, None),
    "airflow (IMAP)": airflow("imap", "ImapHook", {"use_ssl": False}),
    "airflow (IMAP, default port)": airflow("imap", "ImapHook", {"use_ssl": False}, None),
    "dagster (STARTTLS mail)": (["dagster"], "dagster/_utils/alert.py", """
from dagster._utils.alert import send_email_via_starttls
send_email_via_starttls("a@x", "pw", ["b@x"], "hi", "127.0.0.1", PORT, "a")"""),
    "dagster (SSL mail)": (["dagster"], "dagster/_utils/alert.py", """
from dagster._utils.alert import send_email_via_ssl
send_email_via_ssl("a@x", "pw", ["b@x"], "hi", "127.0.0.1", PORT, "a")"""),
    "dagster-mysql": (["dagster-mysql"], "dagster_mysql/utils.py", """
from dagster_mysql.utils import wait_for_connection
wait_for_connection(f"mysql+mysqlconnector://u:p@127.0.0.1:{PORT}/db")"""),
    "prefect-email": (["prefect-email"], "prefect_email/credentials.py", """
from prefect_email import EmailServerCredentials
EmailServerCredentials(smtp_server="127.0.0.1", smtp_type="STARTTLS", smtp_port=PORT).get_server()"""),
    "feast (MySQL online store)": (["feast[mysql]"], "mysql_online_store/mysql.py", """
from types import SimpleNamespace
from feast.infra.online_stores.mysql_online_store.mysql import MySQLOnlineStore, MySQLOnlineStoreConfig
MySQLOnlineStore()._get_conn(SimpleNamespace(online_store=MySQLOnlineStoreConfig(host="127.0.0.1", port=PORT)))"""),
    "llama-index-readers-remote": (["llama-index-readers-remote"], "readers/remote/base.py", """
from llama_index.readers.remote import RemoteReader
RemoteReader().load_data(url=f"http://127.0.0.1:{PORT}/a.html")"""),
    "great_expectations (mail)": (["great_expectations"], "checkpoint/actions.py", """
from types import SimpleNamespace
from great_expectations.checkpoint.actions import EmailAction
action = EmailAction(name="a", smtp_address="127.0.0.1", smtp_port=str(PORT), receiver_emails="b@x", use_tls=True)
provider = SimpleNamespace(substitute_config=lambda value: value)
object.__setattr__(action, "_resolve_context", lambda: SimpleNamespace(context=SimpleNamespace(config_provider=provider)))
action._send_email("title", "<p>hi</p>", ["b@x"])"""),
}

server = socket.create_server(("127.0.0.1", 0), backlog=200)
PORT = server.getsockname()[1]
kept = []


def accept():
    while True:
        kept.append(server.accept())


def run(name, packages, file, code):
    program = (f"PORT = {PORT}\nimport faulthandler, sys\nfrom importlib.metadata import version\n"
               f"print(*(f'{{p}} {{version(p)}}' for p in {[p.split('[')[0] for p in packages]}), flush=True)\n"
               f"faulthandler.dump_traceback_later({LIMIT}, exit=True)\n{code}\nprint('returned')")
    out = subprocess.run(["uv", "run", "--no-project", "--python", "3.12", *(x for p in packages for x in ("--with", p)),
                          "python", "-c", program], capture_output=True, text=True)
    lines = re.findall(rf'File ".*({re.escape(file)})", line (\d+) in (\S+)', out.stderr)
    if "Timeout (" in out.stderr and lines:
        path, line, function = lines[0]
        print(f"{out.stdout.strip()}: {name}: still waiting after {LIMIT}s in {path}:{line} ({function})", flush=True)
    else:
        print(f"{name}: NOT BLOCKED\n{out.stdout[-500:]}{out.stderr[-1500:]}", flush=True)


threading.Thread(target=accept, daemon=True).start()
only = sys.argv[1] if len(sys.argv) > 1 else ""
threads = [threading.Thread(target=run, args=(n, *c)) for n, c in CASES.items() if n.startswith(only)]
for t in threads:
    t.start()
for t in threads:
    t.join()
