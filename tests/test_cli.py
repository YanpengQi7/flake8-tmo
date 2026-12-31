"""Run the flake8-tmo command the way a user does."""
import json
import os
import re
import subprocess
import sys
import sysconfig
from importlib.metadata import version
from pathlib import Path

import pytest

from flake8_tmo.rules import CODES, TITLES

BAD = "import psycopg2\npsycopg2.connect()\n"
BAD_LINE = ":2:1: TMO202 psycopg2.connect without connect_timeout can block forever while connecting (for example, add connect_timeout=5)"
GOOD = "import psycopg2\npsycopg2.connect(connect_timeout=3)\n"


def tmo(cwd, *args, **kwargs):
    out = subprocess.run(
        [sys.executable, "-m", "flake8_tmo", *map(str, args)],
        cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=60, **kwargs,
    )
    assert "Traceback" not in out.stderr, out.stderr
    return out


def write(root, files):
    for name, source in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(source if isinstance(source, bytes) else source.encode())


def reported(out):
    return [re.split(r":\d", line)[0].replace(os.sep, "/") for line in out.stdout.splitlines()]


# what it prints and returns

def test_findings(tmp_path):
    write(tmp_path, {"pkg/a.py": BAD, "ok.py": GOOD})
    out = tmo(tmp_path, ".")
    assert out.stdout == f"{Path('pkg/a.py')}{BAD_LINE}\n"
    assert out.stderr == "1 problem in 2 files.\n"
    assert out.returncode == 1


def test_hint_about_tests(tmp_path):
    write(tmp_path, {"a.py": BAD, "tests/b.py": BAD, "pkg/test_c.py": BAD, "pkg/latest.py": BAD})
    out = tmo(tmp_path, ".")
    assert "4 problems in 4 files.\n2 of them in tests: " in out.stderr
    exclude = out.stderr.split("add ")[1].split(" to skip")[0]
    assert "'" not in exclude  # cmd.exe on Windows would keep them, and the option would then skip nothing
    exclude = exclude.replace('"', "")
    out = tmo(tmp_path, ".", exclude)  # what the hint says must work
    assert reported(out) == ["a.py", "pkg/latest.py"]
    assert "tests" not in out.stderr


def test_hint_about_an_unknown_version(tmp_path):
    write(tmp_path, {
        "a.py": "import redis\nredis.Redis()\nredis.Redis(socket_timeout=5)\nredis.Redis()\n",
        "b.py": "import sqlalchemy\nsqlalchemy.create_engine('postgresql://h/d')\n",
    })
    out = tmo(tmp_path, ".")
    assert (out.returncode, out.stdout) == (0, "")
    assert "2 more calls without a timeout, a problem only with redis below 8.0." in out.stderr
    assert "1 more call without a timeout, a problem only with sqlalchemy below 2.1." in out.stderr
    hints = [line.split("add ")[1].split(" if")[0] for line in out.stderr.splitlines()[1:]]
    out = tmo(tmp_path, ".", *hints)  # what the hints say must work
    assert reported(out) == ["a.py", "a.py", "b.py"]
    assert out.stderr == "3 problems in 2 files.\n"
    assert "redis" not in tmo(tmp_path, ".", "--ignore=TMO101").stderr
    write(tmp_path, {"requirements.txt": "redis>=8\nsqlalchemy>=2.1\n"})
    assert tmo(tmp_path, ".").stderr == "0 problems in 2 files.\n"


def test_no_findings(tmp_path):
    write(tmp_path, {"ok.py": GOOD, "empty.py": ""})
    out = tmo(tmp_path, ".")
    assert (out.returncode, out.stdout, out.stderr) == (0, "", "0 problems in 2 files.\n")


def test_no_arguments_means_the_current_directory(tmp_path):
    write(tmp_path, {"a.py": BAD})
    assert reported(tmo(tmp_path)) == ["a.py"]


def test_installed_script(tmp_path):
    write(tmp_path, {"a.py": BAD})
    script = Path(sysconfig.get_path("scripts")) / ("flake8-tmo.exe" if os.name == "nt" else "flake8-tmo")
    out = subprocess.run([script, "."], cwd=tmp_path, capture_output=True, text=True)
    assert out.returncode == 1
    assert BAD_LINE in out.stdout


def test_version(tmp_path):
    assert tmo(tmp_path, "--version").stdout.strip() == f"flake8-tmo {version('flake8-tmo')}"


# nothing that was not checked may look like a pass

@pytest.mark.parametrize("name,source,message", [
    ("broken.py", "def broken(:\n", "broken.py:1: error: cannot parse"),
    ("latin.py", b"x = '\xe9'\n", "latin.py:1: error: cannot parse"),
    ("codec.py", "# coding: nonsense\n", "codec.py: error: cannot parse"),
    ("null.py", b"x = 1\0\n", "error: cannot parse"),
    ("deep.py", "x = " + "-" * 100_000 + "1\n", "error: cannot parse"),
])
def test_file_that_does_not_parse(tmp_path, name, source, message):
    write(tmp_path, {name: source, "a.py": BAD, "z.py": BAD})
    out = tmo(tmp_path, ".")
    assert out.returncode == 2
    assert message in out.stderr
    assert reported(out) == ["a.py", "z.py"]  # the other files are still checked
    assert "1 error: not everything was checked." in out.stderr


def test_missing_path(tmp_path):
    write(tmp_path, {"a.py": GOOD})
    out = tmo(tmp_path, "a.py", "nope.py", "nope/")
    assert out.returncode == 2
    assert "nope.py: error: No such file or directory" in out.stderr
    assert "nope/: error:" in out.stderr


@pytest.mark.parametrize("args", [["docs"], [".", "--exclude=*.py"]])
def test_directory_without_python_files(tmp_path, args):
    write(tmp_path, {"docs/readme.md": "", "a.py": GOOD})
    out = tmo(tmp_path, *args)
    assert out.returncode == 2
    assert "error: no Python files found" in out.stderr


@pytest.mark.skipif(os.name == "nt", reason="needs symlinks and pipes")
def test_broken_link_and_pipe(tmp_path):
    write(tmp_path, {"a.py": GOOD})
    (tmp_path / "link.py").symlink_to("nowhere.py")
    os.mkfifo(tmp_path / "pipe.py")
    out = tmo(tmp_path, ".")
    assert out.returncode == 2
    assert "link.py: error: No such file" in out.stderr
    assert "pipe.py: error: not a regular file" in out.stderr


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="root can read everything")
def test_unreadable_file_and_directory(tmp_path):
    write(tmp_path, {"a.py": GOOD, "secret.py": GOOD, "private/b.py": BAD})
    (tmp_path / "secret.py").chmod(0)
    (tmp_path / "private").chmod(0)
    try:
        out = tmo(tmp_path, ".")
    finally:
        (tmp_path / "private").chmod(0o700)
    assert out.returncode == 2
    assert "secret.py: error: Permission denied" in out.stderr
    assert "private: error: Permission denied" in out.stderr


@pytest.mark.parametrize("args", [
    ["--min-versions=redis"], ["--min-versions=redis<8"], ["--extend-select=TMO92"],
    ["--ignore=E501"], ["--nonsense"],
])
def test_bad_option(tmp_path, args):
    write(tmp_path, {"a.py": GOOD})
    assert tmo(tmp_path, ".", *args).returncode == 2


def test_closed_output_is_not_a_crash(tmp_path):
    write(tmp_path, {"a.py": "import psycopg2\n" + "psycopg2.connect()\n" * 5000})
    tmo = subprocess.Popen(
        [sys.executable, "-m", "flake8_tmo", "."], cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    assert BAD_LINE in tmo.stdout.readline()
    tmo.stdout.close()  # like "| head -n 1"
    errors = tmo.stderr.read()
    assert tmo.wait(60) == 2
    assert "Traceback" not in errors and "Exception ignored" not in errors


# which files it looks at

def test_skipped_directories(tmp_path):
    write(tmp_path, {
        "src/a.py": BAD, ".github/b.py": BAD, "build/c.py": BAD, "note.txt": BAD,
        ".git/x.py": BAD, ".tox/x.py": BAD, "node_modules/x.py": BAD, "old.egg/x.py": BAD,
        "my-env/pyvenv.cfg": "", "my-env/lib/x.py": BAD,
        "conda/conda-meta/history": "", "conda/lib/x.py": BAD,
    })
    assert reported(tmo(tmp_path, ".")) == [".github/b.py", "build/c.py", "src/a.py"]


def test_a_path_you_name_is_always_checked(tmp_path):
    write(tmp_path, {"env/pyvenv.cfg": "", "env/x.py": BAD, "script": BAD})
    assert reported(tmo(tmp_path, "env", "script")) == ["env/x.py", "script"]


@pytest.mark.parametrize("args,expected", [
    (["--exclude=tests"], ["src/gen/b.py", "src/x_pb2.py"]),
    (["--exclude=tests/"], ["src/gen/b.py", "src/tests/c.py", "src/x_pb2.py"]),
    (["--exclude=src/gen", "--exclude=*_pb2.py"], ["src/tests/c.py", "tests/a.py"]),
    (["--exclude=./src/gen, *_pb2.py ,tests"], []),
    (["--exclude=src/*/b.py"], ["src/tests/c.py", "src/x_pb2.py", "tests/a.py"]),
])
def test_exclude(tmp_path, args, expected):
    write(tmp_path, {
        "tests/a.py": BAD, "src/gen/b.py": BAD, "src/tests/c.py": BAD, "src/x_pb2.py": BAD, "ok.py": GOOD,
    })
    assert sorted(reported(tmo(tmp_path, ".", *args))) == expected
    assert sorted(reported(tmo(tmp_path, tmp_path, *args))) == [str(tmp_path / e).replace(os.sep, "/") for e in expected]


@pytest.mark.skipif(os.name != "nt", reason="elsewhere a backslash and another case are another name")
@pytest.mark.parametrize("args", [["--exclude=src\\gen,TESTS"], ["--exclude=SRC/Gen/,.\\tests"], ["--exclude=src\\*\\b.py,Tests\\"]])
def test_exclude_on_windows(tmp_path, args):
    write(tmp_path, {"tests/a.py": BAD, "src/gen/b.py": BAD, "src/c.py": BAD})
    assert reported(tmo(tmp_path, ".", *args)) == ["src/c.py"]
    other = str(tmp_path)[0].swapcase() + str(tmp_path)[1:]  # c: and C: are the same drive
    assert [path[3:] for path in reported(tmo(tmp_path, other, *args))] == [str(tmp_path / "src/c.py")[3:].replace(os.sep, "/")]


def test_a_file_named_twice_is_reported_once(tmp_path):
    write(tmp_path, {"a.py": BAD})
    assert reported(tmo(tmp_path, "a.py", ".", tmp_path / "a.py")) == ["a.py"]


# which findings it reports

OPTIONAL = "import redis\nredis.Redis(socket_timeout=None)\nredis.from_url(URL)\n"


def found(out):
    return [line.split()[1] for line in out.stdout.splitlines()]


def test_optional_codes(tmp_path):
    write(tmp_path, {"a.py": OPTIONAL})
    out = tmo(tmp_path, ".")
    assert found(out) == [] and out.returncode == 0
    assert "1 more call with a URL that is not a literal: add --extend-select=TMO902" in out.stderr
    assert "more call" not in tmo(tmp_path, ".", "--ignore=TMO902").stderr
    out = tmo(tmp_path, ".", "--extend-select=TMO902")
    assert found(out) == ["TMO902"] and out.returncode == 1
    assert "more call" not in out.stderr
    assert found(tmo(tmp_path, ".", "--extend-select=TMO901,TMO902")) == ["TMO901", "TMO902"]


def test_ignore(tmp_path):
    write(tmp_path, {"a.py": BAD + "import smtplib\nsmtplib.SMTP('h')\n"})
    assert found(tmo(tmp_path, ".")) == ["TMO202", "TMO501"]
    assert found(tmo(tmp_path, ".", "--ignore=TMO5")) == ["TMO202"]
    out = tmo(tmp_path, ".", "--ignore=TMO202, TMO501")
    assert found(out) == [] and out.returncode == 0


def test_redis_version(tmp_path):
    write(tmp_path, {"app/a.py": "import redis\nredis.Redis()\n"})
    assert found(tmo(tmp_path, ".")) == []
    assert found(tmo(tmp_path, ".", "--min-versions=redis=7.4")) == ["TMO101"]
    write(tmp_path, {"pyproject.toml": "[project]\ndependencies = ['redis>=5']\n"})
    assert found(tmo(tmp_path, ".")) == ["TMO101"]
    assert found(tmo(tmp_path / "app", "a.py")) == ["TMO101"]
    assert found(tmo(tmp_path, ".", "--min-versions=redis=8")) == []


@pytest.mark.parametrize("encoding", ["utf-16", "utf-8-sig"])
def test_requirements_written_by_powershell(tmp_path, encoding):
    write(tmp_path, {"a.py": "import redis\nredis.Redis()\n", "requirements.txt": "redis==5.0.1\r\nsix==1.17.0\r\n".encode(encoding)})
    assert found(tmo(tmp_path, ".")) == ["TMO101"]


# output for other programs

def test_json(tmp_path):
    write(tmp_path, {"a.py": BAD, "broken.py": "x = 1\ndef broken(:\n"})
    out = tmo(tmp_path, ".", "--format=json")
    assert out.returncode == 2
    data = json.loads(out.stdout)
    assert data["files_checked"] == 1
    assert [(f["path"], f["line"], f["column"], f["code"]) for f in data["findings"]] == [("a.py", 2, 1, "TMO202")]
    assert data["findings"][0]["message"].startswith("psycopg2.connect without connect_timeout")
    assert [(e["path"], e["line"]) for e in data["errors"]] == [("broken.py", 2)]


def test_json_without_findings(tmp_path):
    write(tmp_path, {"a.py": GOOD})
    out = tmo(tmp_path, ".", "--format=json")
    assert out.returncode == 0
    assert json.loads(out.stdout) == {"findings": [], "errors": [], "files_checked": 1}


def test_sarif(tmp_path):
    write(tmp_path, {"my app/a.py": BAD, "broken.py": "def broken(:\n"})
    for path in (".", tmp_path):  # code scanning needs paths that start at the repository
        out = tmo(tmp_path, path, "--format=sarif")
        assert out.returncode == 2
        (run,) = json.loads(out.stdout)["runs"]
        (result,) = run["results"]
        assert result["ruleId"] == "TMO202"
        assert result["locations"] == [{"physicalLocation": {
            "artifactLocation": {"uri": "my%20app/a.py"}, "region": {"startLine": 2, "startColumn": 1},
        }}]
        assert [rule["id"] for rule in run["tool"]["driver"]["rules"]] == ["TMO202"]
        (error,) = run["invocations"][0]["toolExecutionNotifications"]
        assert error["message"]["text"].startswith("cannot parse")


def test_every_code_has_a_title():
    assert set(TITLES) == set(CODES)


@pytest.mark.skipif(os.name == "nt", reason="the name is not allowed there")
def test_github_annotations(tmp_path):
    write(tmp_path, {"a,b:c%.py": BAD, "broken.py": "def broken(:\n"})
    out = tmo(tmp_path, ".", "--format=github")
    first, second = out.stdout.splitlines()
    assert first == "::error file=a%2Cb%3Ac%25.py,line=2,col=1,title=TMO202::a,b:c%25.py" + BAD_LINE
    assert second.startswith("::error file=broken.py,line=1,title=cannot check::broken.py:1: error: cannot parse")
    assert out.returncode == 2


def test_github_annotations_in_any_language(tmp_path):
    write(tmp_path, {"src/caf\u00e9 \u4e2d.py": BAD})
    env = {**os.environ, "PYTHONIOENCODING": "cp1252:strict"}  # like a pipe on Windows
    out = tmo(tmp_path, ".", "--format=github", env=env)
    assert out.stdout.startswith("::error file=src/caf\u00e9 \u4e2d.py,line=2,")


def test_sarif_outside_the_current_directory(tmp_path):
    write(tmp_path, {"here/a.py": GOOD, "there/a b.py": BAD})
    out = tmo(tmp_path / "here", tmp_path / "there", "--format=sarif")
    uri = json.loads(out.stdout)["runs"][0]["results"][0]["locations"][0]["physicalLocation"]["artifactLocation"]["uri"]
    assert uri == (tmp_path / "there/a b.py").as_uri().removeprefix("" if os.name == "nt" else "file://")


# [tool.flake8-tmo] in pyproject.toml

def test_config(tmp_path):
    write(tmp_path, {
        "pyproject.toml": """[tool.flake8-tmo]
exclude = ["tests", "src/gen"]
ignore = ["TMO5"]
extend-select = ["TMO902"]
min-versions = ["redis=7.4"]
""",
        "tests/a.py": BAD, "src/gen/b.py": BAD,
        "src/c.py": "import redis, smtplib\nredis.Redis()\nredis.from_url(URL)\nsmtplib.SMTP('h')\n",
    })
    assert found(tmo(tmp_path, ".")) == ["TMO101", "TMO902"]
    # the same from a subdirectory, where a path in the file still starts at the file
    assert found(tmo(tmp_path / "src", ".")) == ["TMO101", "TMO902"]
    # options are added to it, and a version on the command line wins
    assert found(tmo(tmp_path, ".", "--ignore=TMO902", "--min-versions=redis=8")) == []
    assert found(tmo(tmp_path, ".", "--isolated")) == ["TMO501", "TMO202", "TMO202"]


def test_config_of_another_repository_is_not_used(tmp_path):
    write(tmp_path, {"pyproject.toml": "[tool.flake8-tmo]\nignore = ['TMO202']\n", "repo/.git/HEAD": "", "repo/a.py": BAD})
    assert found(tmo(tmp_path / "repo", ".")) == ["TMO202"]


@pytest.mark.parametrize("text,message", [
    ("[tool.flake8-tmo]\nignores = ['TMO5']", "no setting 'ignores'"),
    ("[tool.flake8-tmo]\nignore = ['E501']", "no rule starts with 'E501'"),
    ("[tool.flake8-tmo]\nexclude = [1]", "exclude must be a list of strings"),
    ("[tool.flake8-tmo]\nmin-versions = ['redis']", "expected name=version"),
    ("[tool]\nflake8-tmo = 1", "must be a table"),
    ("[tool.flake8-tmo", "pyproject.toml: "),
])
def test_bad_config_is_a_clear_error(tmp_path, text, message):
    write(tmp_path, {"pyproject.toml": text, "a.py": GOOD})
    out = tmo(tmp_path, ".")
    assert out.returncode == 2
    assert message in out.stderr


# the same comments silence the same lines as in flake8

NOQA = """\
import psycopg2
psycopg2.connect()  # noqa
psycopg2.connect()  # NOQA:TMO202
psycopg2.connect()  # noqa: E501, TMO2
psycopg2.connect()  # noqa: E501 TMO202 because of this
psycopg2.connect()  # noqa: E501
psycopg2.connect()  # noqa: tmo202
psycopg2.connect()  # noqa : TMO202
psycopg2.connect()  # noqa because
psycopg2.connect()  #noqa
psycopg2.connect(  # noqa: TMO202
    host="h",
)
psycopg2.connect(
    host="h",
)  # noqa: TMO202
psycopg2.connect(host='''
h''')  # noqa: TMO202
x = 1 + \\
    psycopg2.connect()  # noqa: TMO202
psycopg2.connect(host="# noqa")
"""


@pytest.mark.parametrize("source", [
    NOQA,
    NOQA.replace("\n", "\r\n"),
    "\ufeff" + NOQA,
    "# coding: latin-1\n# é\n" + NOQA,
    "# flake8: noqa\n" + BAD,
    BAD + "    # flake8: NOQA\n",
    BAD + "x = 1  # flake8: noqa\n",
    BAD + "# flake8: noqa: E501\n",
    "x = '\\d'\n" + BAD,
    "é = 1; import psycopg2; psycopg2.connect()\n",
    "def f():\n    import psycopg2\n\n    return [psycopg2.connect()]",
])
def test_same_result_as_the_plugin(tmp_path, source):
    data = source.encode("latin-1" if "latin-1" in source else "utf-8")
    write(tmp_path, {"a.py": data})
    flake8 = subprocess.run(
        [sys.executable, "-m", "flake8", "--isolated", "--select=TMO", "a.py"],
        cwd=tmp_path, capture_output=True, text=True,
    )
    out = tmo(tmp_path, "a.py")
    assert out.stdout == flake8.stdout
    assert out.returncode == flake8.returncode
