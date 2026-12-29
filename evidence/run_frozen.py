"""Start the database servers, freeze them, and time each call.

usage: python run_frozen.py PG_BIN_DIR REDIS_SERVER MARIADB_INSTALL_DB MARIADBD [PREFIX]
"""
import os, pathlib, re, signal, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).parent
LIMIT = 48
pg_bin, redis_server, mariadb_install, mariadbd = pathlib.Path(sys.argv[1]), *sys.argv[2:5]
prefix = "".join(sys.argv[5:6])
work = pathlib.Path(tempfile.mkdtemp())
quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}


def descendants(pid):
    rows = subprocess.check_output(["ps", "-axo", "pid=,ppid="], text=True).split("\n")
    pairs = [tuple(map(int, r.split())) for r in rows if r.strip()]
    found = [pid]
    for parent in found:
        found += [c for c, p in pairs if p == parent]
    return found


subprocess.run([pg_bin / "initdb", "-D", work / "pg", "-U", "postgres", "--auth=trust"], check=True, **quiet)
subprocess.run([mariadb_install, "--no-defaults", f"--datadir={work / 'my'}", "--auth-root-authentication-method=normal"], check=True, **quiet)
servers = [
    subprocess.Popen([pg_bin / "postgres", "-D", work / "pg", "-p", "7432", "-h", "127.0.0.1", "-k", ""], **quiet),
    subprocess.Popen([redis_server, "--port", "7379", "--save", "", "--dir", work], **quiet),
    subprocess.Popen([sys.executable, HERE / "fake_mongod.py"], **quiet),
    subprocess.Popen([mariadbd, "--no-defaults", f"--datadir={work / 'my'}", "--port=7306", "--bind-address=127.0.0.1",
                      f"--socket={work / 'my.sock'}", f"--pid-file={work / 'my.pid'}"], **quiet),
]
frozen = []
try:
    time.sleep(3)
    names = re.findall(r"^def (\w+)\(\):", (HERE / "frozen_cases.py").read_text(), re.M)
    names = [n for n in names if n != "wait" and n.startswith(prefix)]
    cases = {n: subprocess.Popen([sys.executable, HERE / "frozen_cases.py", n, work],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
             for n in names}
    end = time.time() + 30
    while time.time() < end and not all((work / f"ready.{n}").exists() or p.poll() is not None
                                        for n, p in cases.items()):
        time.sleep(0.1)
    frozen = [pid for s in servers for pid in descendants(s.pid)]
    for pid in frozen:
        os.kill(pid, signal.SIGSTOP)
    (work / "frozen").touch()
    start = time.time()
    for name, proc in cases.items():
        try:
            out, _ = proc.communicate(timeout=max(0.1, start + LIMIT - time.time()))
            lines = out.strip().splitlines()
            print(next((x for x in lines if x.startswith(f"{name}: ")), lines[-1]), flush=True)
        except subprocess.TimeoutExpired:
            proc.kill()
            print(f"{name}: still blocked after {LIMIT}s", flush=True)
finally:
    for pid in frozen:
        os.kill(pid, signal.SIGCONT)
    for s in servers:
        s.send_signal(signal.SIGTERM if s.args[0] == mariadbd else signal.SIGINT)
    for s in servers:
        s.wait(timeout=20)
