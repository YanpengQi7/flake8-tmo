"""Run the real flake8 command, so the entry point and options are covered."""
import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).parent.parent

SOURCE = """\
import redis

redis.Redis()
redis.Redis()  # noqa: TMO101
redis.Redis(socket_timeout=None)
redis.from_url(URL)
"""


def flake8(tmp_path, *args):
    (tmp_path / "app.py").write_text(SOURCE)
    out = subprocess.run(
        [sys.executable, "-m", "flake8", "--isolated", "--select=TMO", *args, "app.py"],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert not out.stderr, out.stderr
    return [f"{line.split(':')[1]} {line.split()[1]}" for line in out.stdout.splitlines()]


def test_min_versions_option(tmp_path):
    assert "3 TMO101" in flake8(tmp_path, "--tmo-min-versions=redis=7.4")
    assert "3 TMO101" not in flake8(tmp_path, "--tmo-min-versions=redis=8")


def test_noqa(tmp_path):
    found = flake8(tmp_path, "--tmo-min-versions=redis=7.4")
    assert "4 TMO101" not in found


def test_optional_codes_are_off_by_default(tmp_path):
    (tmp_path / "app.py").write_text(SOURCE)
    out = subprocess.run(
        [sys.executable, "-m", "flake8", "--isolated", "--tmo-min-versions=redis=7.4", "app.py"],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert "TMO101" in out.stdout
    assert "TMO901" not in out.stdout and "TMO902" not in out.stdout


@pytest.mark.parametrize("value", ["redis=7.4", "redis==7.4", "redis>=7.4", "Redis=7.4", "redis=7.4rc1"])
def test_min_versions_spelling(tmp_path, value):
    assert "3 TMO101" in flake8(tmp_path, f"--tmo-min-versions={value}")


@pytest.mark.parametrize("value", ["redis", "redis=", "redis=new", "redis<8", "=7"])
def test_bad_min_versions_is_a_clear_error(tmp_path, value):
    (tmp_path / "app.py").write_text(SOURCE)
    out = subprocess.run(
        [sys.executable, "-m", "flake8", "--isolated", f"--tmo-min-versions={value}", "app.py"],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert out.returncode == 1
    assert "tmo-min-versions" in out.stdout + out.stderr
    assert "Traceback" not in out.stderr


@pytest.mark.parametrize("file", ["action.yml", ".pre-commit-hooks.yaml"])
@pytest.mark.parametrize("source,code", [
    ("import psycopg2\npsycopg2.connect()\n", "TMO202"),
    ("def broken(:\n", "E999"),
    (None, "E902"),  # the path does not exist
])
def test_shipped_select_fails_when_it_should(tmp_path, file, source, code):
    select = re.search(r"--select=\S+", (ROOT / file).read_text()).group()
    if source:
        (tmp_path / "app.py").write_text(source)
    out = subprocess.run(
        [sys.executable, "-m", "flake8", "--isolated", select, "app.py"],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert code in out.stdout
    assert out.returncode == 1
