import subprocess
import sys

from helpers import FIXTURES

AT = "2026-03-02T10:00"


def run(*args):
    cmd = [sys.executable, "-m", "office_access.cli", "report", str(FIXTURES), *args]
    return subprocess.run(cmd, capture_output=True, text=True)


def test_report_runs():
    assert run("--at", AT).returncode == 0


def section(stdout: str, building_id: str) -> str:
    """The report section for one building (sections are separated by a blank line)."""
    return next(s for s in stdout.split("\n\n") if f"({building_id})" in s.splitlines()[0])


def test_badge_report():
    r = run("--badge", "HID-1001", "--at", AT)
    north = section(r.stdout, "north-tower")
    assert "badge HID-1001 (Priya Natarajan)" in north
    assert "office" in north
    assert "server-room" not in north


def test_badge_from_another_building_gets_public_access():
    """HID-1001 is a North Tower badge. In The Annex it opens no badge doors, but its
    holder can still go wherever someone without a badge can."""
    r = run("--badge", "HID-1001", "--at", AT)
    annex = section(r.stdout, "annex")
    public = section(run("--at", AT).stdout, "annex")
    assert "badge not issued here; public access only" in annex
    assert annex.splitlines()[2:] == public.splitlines()[1:]  # same rooms, same paths
    assert "meeting-room" not in annex  # badge door: a foreign badge does not open it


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
