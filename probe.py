import os, subprocess, sys, tempfile, pathlib
root = pathlib.Path(tempfile.mkdtemp(prefix="Probe"))
print("tmp", root, "real", os.path.realpath(root))
BAD = "import psycopg2\npsycopg2.connect()\n"
def w(n, s=BAD, **k):
    p = root / n; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(s if isinstance(s, bytes) else s.encode()); return p
def go(title, *a, cwd=root, **k):
    r = subprocess.run([sys.executable, "-m", "flake8_tmo", *map(str, a)], cwd=cwd, capture_output=True, **k)
    print("##", title, "->", r.returncode); print(r.stdout[:900]); print(r.stderr[-900:], flush=True)
w("src/gen/b.py"); w("src/c.py"); w("tests/a.py")
go("backslash exclude", ".", r"--exclude=src\gen")
go("case exclude", ".", "--exclude=SRC/Gen,TESTS")
go("abs root", root, "--exclude=src/gen")
if os.name == "nt":
    sw = str(root); sw = (sw[0].lower() if sw[0].isupper() else sw[0].upper()) + sw[1:]
    go("drive case", sw, "--exclude=src/gen")
    go("sarif drive", sw, "--format=sarif", "--exclude=src/gen,tests")
    go("sarif outside", root / "src", "--format=sarif", cwd=root / "tests")
go("github", ".", "--format=github")
go("json", ".", "--format=json")
w("u/café.py"); w("u/中文.py"); go("unicode text", "u"); go("unicode github", "u", "--format=github"); go("unicode sarif", "u", "--format=sarif")
w("case/A.PY"); w("case/a2.py"); go("upper extension", "case")
long = "d" * 60
try:
    p = str(root) + "".join(os.sep + long + str(i) for i in range(6))
    pre = "\\\\?\\" if os.name == "nt" else ""
    os.makedirs(pre + p); open(pre + p + os.sep + "z.py", "w").write(BAD)
    go("long path", ".", "--exclude=src,tests,u,case")
except OSError as e: print("long", e)
p = w("many/a.py", "import psycopg2\n" + "psycopg2.connect()\n" * 5000)
pr = subprocess.Popen([sys.executable, "-m", "flake8_tmo", "many"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
pr.stdout.readline(); pr.stdout.close(); e = pr.stderr.read(); print("## closed pipe", pr.wait(), e[-900:])
for i in range(12): w(f"mp/m{i}.py", "import redis\nredis.Redis()\n")
for opt in ([], ["--tmo-min-versions=redis=7.4"]):
    r = subprocess.run([sys.executable, "-m", "flake8", "--isolated", "--select=TMO", "-j4", *opt, "mp"], cwd=root, capture_output=True, text=True)
    print("## flake8 jobs", opt, r.returncode, len(r.stdout.splitlines()), r.stdout[:200], r.stderr[-300:])
