"""Run the real flake8 command, so the entry point and options are covered."""
import subprocess
import sys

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
