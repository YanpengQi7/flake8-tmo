"""Run every case in silent_cases.py and print how long each call stayed blocked.

usage: python run_silent.py [--only PREFIX,PREFIX]   (libraries must be installed)
LIMIT=180 in the environment waits longer than the usual 65 s.
"""
import os, pathlib, re, socket, subprocess, sys, threading

HERE = pathlib.Path(__file__).parent
LIMIT = int(os.environ.get("LIMIT", 65))

server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("127.0.0.1", 7999))
server.listen(200)
kept = []


def accept():
    while True:
        kept.append(server.accept())


def run(name):
    try:
        out = subprocess.run([sys.executable, str(HERE / "silent_cases.py"), name],
                             capture_output=True, text=True, timeout=LIMIT)
        print(out.stdout.strip() or f"{name}: {out.stderr.strip().splitlines()[-1]}", flush=True)
    except subprocess.TimeoutExpired:
        print(f"{name}: still blocked after {LIMIT}s", flush=True)


threading.Thread(target=accept, daemon=True).start()
prefixes = tuple(sys.argv[2].split(",")) if sys.argv[1:2] == ["--only"] else ("",)
names = re.findall(r"^def (\w+)\(\):", (HERE / "silent_cases.py").read_text(), re.M)
threads = [threading.Thread(target=run, args=(n,)) for n in names if n.startswith(prefixes)]
for t in threads:
    t.start()
for t in threads:
    t.join()
