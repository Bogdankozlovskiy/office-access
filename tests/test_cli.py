import subprocess
import sys

from helpers import FIXTURES

AT = "2026-03-02T10:00"


def run(*args):
    cmd = [sys.executable, "-m", "office_access.cli", "report", str(FIXTURES), *args]
    return subprocess.run(cmd, capture_output=True, text=True)


def test_report_runs():
    assert run("--at", AT).returncode == 0


def test_badge_report():
    r = run("--badge", "HID-1001", "--at", AT)
    assert "badge HID-1001 (Priya Natarajan)" in r.stdout
    assert "office" in r.stdout
    assert "server-room" not in r.stdout


def test_unknown_badge_exits_1():
    r = run("--badge", "NOPE", "--at", AT)
    assert r.returncode == 1
    assert "NOPE" in r.stderr
    assert "Traceback" not in r.stderr


def test_bad_at_exits_2():
    r = run("--at", "yesterday")
    assert r.returncode == 2
    assert "Traceback" not in r.stderr


def test_timezone_aware_at_exits_2():
    r = run("--badge", "HID-2002", "--at", "2026-03-02T10:00+01:00")
    assert r.returncode == 2
    assert "Traceback" not in r.stderr
