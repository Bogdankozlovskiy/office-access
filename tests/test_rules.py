from datetime import datetime, time

from office_access.model import Badge, Hours, Rule
from office_access.rules import allows, within_hours

WORK = datetime(2026, 3, 2, 10, 0)
NIGHT = datetime(2026, 3, 2, 23, 30)
STAFF = Badge("HID-1001", "Priya Natarajan", "hid", frozenset({"staff"}))
CLEANER = Badge("HID-3003", "Marcus Lee", "hid", frozenset({"cleaning"}))
EXPIRED = Badge("HID-2002", "Dana Whitfield", "hid", frozenset({"visitor"}), datetime(2026, 1, 31))


def test_badge_door_rejects_no_badge():
    assert allows(Rule("badge", frozenset({"staff"})), None, WORK) is False


def test_open_door_admits_no_badge():
    assert allows(Rule("open"), None, WORK) is True


def test_open_door_admits_expired_badge():
    """valid_until only stops a badge from opening badge doors."""
    assert allows(Rule("open"), EXPIRED, WORK) is True


def test_open_door_does_not_depend_on_time():
    for hour in (0, 3, 6, 12, 18, 22, 23):
        assert allows(Rule("open"), None, datetime(2026, 3, 2, hour, 30)) is True


def test_badge_door_matches_any_group():
    assert allows(Rule("badge", frozenset({"staff", "it"})), STAFF, WORK) is True


def test_badge_door_rejects_wrong_group():
    assert allows(Rule("badge", frozenset({"it"})), STAFF, WORK) is False


def test_badge_door_rejects_expired_badge():
    assert allows(Rule("badge", frozenset({"visitor"})), EXPIRED, WORK) is False


def test_valid_until_is_exclusive():
    assert allows(Rule("badge", frozenset({"visitor"})), EXPIRED, datetime(2026, 1, 31)) is False


def test_hours_same_day():
    office = Hours(time(9), time(17))
    assert within_hours(office, time(10)) is True
    assert within_hours(office, time(8)) is False


def test_hours_include_start_exclude_end():
    office = Hours(time(8), time(18))
    assert within_hours(office, time(8)) is True
    assert within_hours(office, time(17, 59)) is True
    assert within_hours(office, time(18)) is False


def test_night_shift_badge_opens_after_hours():
    rule = Rule("badge", frozenset({"cleaning", "facilities"}), Hours(time(22), time(6)))
    assert allows(rule, CLEANER, NIGHT) is True
    assert allows(rule, CLEANER, WORK) is False


def test_hours_across_midnight():
    night = Hours(time(22), time(6))
    assert within_hours(night, time(22)) is True
    assert within_hours(night, time(23, 30)) is True
    assert within_hours(night, time(0)) is True
    assert within_hours(night, time(5, 59)) is True
    assert within_hours(night, time(6)) is False
    assert within_hours(night, time(12)) is False
    assert within_hours(night, time(21, 59)) is False
