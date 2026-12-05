import json
from datetime import datetime, time
from pathlib import Path
from typing import Any

from office_access.model import STREET, Badge, Building, Door, Hours, Room, Rule

RULE_KINDS = {"open", "badge"}


class LoadError(ValueError):
    pass


def load_buildings(directory: Path) -> list[Building]:
    buildings: dict[str, Building] = {}
    for path in sorted(directory.glob("*.json")):
        building = load_building(path)
        if building.id in buildings:
            raise LoadError(f"duplicate building id {building.id!r} in {path.name}")
        buildings[building.id] = building
    return sorted(buildings.values(), key=lambda b: b.id)


def load_building(path: Path) -> Building:
    """Load one building file; every error names the file, so a directory of many is debuggable."""
    with path.open(encoding="utf-8") as handle:
        try:
            data = json.load(handle)
        except json.JSONDecodeError as exc:
            raise LoadError(f"{path.name}: invalid JSON: {exc}") from None
    try:
        return building_from_dict(data)
    except LoadError as exc:
        raise LoadError(f"{path.name}: {exc}") from None


def building_from_dict(data: Any) -> Building:
    data = _object(data, "building")
    rooms: dict[str, Room] = {}
    for i, raw in enumerate(_list(data, "rooms", "building")):
        raw = _object(raw, f"rooms[{i}]")
        where = f"rooms[{i}]"
        room_id = _room_id(_str(raw, "id", where))
        if room_id == STREET:
            raise LoadError(f"room id {raw['id']!r} is reserved for the street outside")
        if room_id in rooms:
            raise LoadError(f"duplicate room id {raw['id']!r} (room ids are case-insensitive)")
        rooms[room_id] = Room(room_id, _str(raw, "name", where))

    doors = [
        _door(_object(raw, f"doors[{i}]"), f"doors[{i}]")
        for i, raw in enumerate(_list(data, "doors", "building"))
    ]
    for door in doors:
        for end in (door.src, door.dst):
            if end != STREET and end not in rooms:
                raise LoadError(f"door {door.id!r} leads to unknown room {end!r}")

    badges: dict[str, Badge] = {}
    for i, raw in enumerate(_list(data, "badges", "building")):
        badge = _badge(_object(raw, f"badges[{i}]"), f"badges[{i}]")
        if badge.id in badges:
            raise LoadError(f"duplicate badge id {badge.id!r}")
        badges[badge.id] = badge

    return Building(
        _str(data, "id", "building"), _str(data, "name", "building"), rooms, doors, badges
    )


# JSON shape checks. A wrong type used to surface as a TypeError traceback, or worse,
# be accepted: "groups": "staff" became the groups {"s", "t", "a", "f"}.


def _object(value: Any, where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise LoadError(f"{where} must be an object, got {_json_type(value)}")
    return value


def _field(raw: dict[str, Any], key: str, where: str) -> Any:
    if key not in raw:
        raise LoadError(f"{where}: missing field {key!r}")
    return raw[key]


def _str(raw: dict[str, Any], key: str, where: str) -> str:
    value = _field(raw, key, where)
    if not isinstance(value, str):
        raise LoadError(f"{where}: {key!r} must be a string, got {_json_type(value)}")
    return value


def _list(raw: dict[str, Any], key: str, where: str) -> list[Any]:
    value = _field(raw, key, where)
    if not isinstance(value, list):
        raise LoadError(f"{where}: {key!r} must be a list, got {_json_type(value)}")
    return value


def _groups(raw: dict[str, Any], where: str) -> frozenset[str]:
    value = raw.get("groups", [])
    if not isinstance(value, list) or not all(isinstance(g, str) for g in value):
        raise LoadError(f"{where}: 'groups' must be a list of strings, got {value!r}")
    return frozenset(value)


def _json_type(value: Any) -> str:
    names = {dict: "an object", list: "a list", str: "a string", bool: "true/false"}
    if value is None:
        return "null"
    return names.get(type(value), type(value).__name__)


def _room_id(raw: str) -> str:
    """Room ids (and "street") are case-insensitive, so store them lower-cased.

    Badge ids are deliberately NOT normalised: they are case-sensitive (see README).
    """
    return raw.casefold()


def _door(raw: dict[str, Any], where: str) -> Door:
    door_id = _str(raw, "id", where)
    where = f"door {door_id!r}"
    two_way = raw.get("two_way", True)
    if not isinstance(two_way, bool):
        raise LoadError(f"{where}: 'two_way' must be true or false, got {two_way!r}")
    rule = _object(_field(raw, "rule", where), f"{where}: 'rule'")
    return Door(
        door_id,
        _room_id(_str(raw, "from", where)),
        _room_id(_str(raw, "to", where)),
        two_way,
        _rule(rule, door_id),
    )


def _rule(raw: dict[str, Any], door_id: str) -> Rule:
    kind = _str(raw, "type", f"door {door_id!r}: 'rule'")
    if kind not in RULE_KINDS:
        raise LoadError(f"door {door_id!r} has unknown rule type {kind!r}")
    if kind == "open":
        # Open doors let anyone through at any time. Rather than silently drop hours or
        # groups (and leave a door the author meant to restrict open all night), reject them.
        for field in ("hours", "groups"):
            if field in raw:
                raise LoadError(f"door {door_id!r} is open to everyone and cannot have {field!r}")
        return Rule("open")
    groups = _groups(raw, f"door {door_id!r}")
    if not groups:
        # A badge door with no groups opens for no badge: a wall, almost certainly a mistake.
        raise LoadError(f"badge door {door_id!r} lists no groups")
    hours = _hours(_str(raw, "hours", f"door {door_id!r}"), door_id) if "hours" in raw else None
    return Rule("badge", groups, hours)


def _hours(raw: str, door_id: str) -> Hours:
    start_text, _, end_text = raw.partition("-")
    try:
        hours = Hours(time.fromisoformat(start_text), time.fromisoformat(end_text))
    except ValueError:
        raise LoadError(f"door {door_id!r}: hours must be 'HH:MM-HH:MM', got {raw!r}") from None
    if hours.start == hours.end:
        raise LoadError(f"door {door_id!r} has empty hours {raw!r}")
    return hours


def _badge(raw: dict[str, Any], where: str) -> Badge:
    badge_id = _str(raw, "id", where)
    where = f"badge {badge_id!r}"
    valid_until = None
    if "valid_until" in raw:
        text = _str(raw, "valid_until", where)
        try:
            valid_until = datetime.fromisoformat(text)
        except ValueError:
            raise LoadError(
                f"{where}: valid_until must be an ISO 8601 date-time, got {text!r}"
            ) from None
        if valid_until.tzinfo is not None:
            # Times are the building's local time without an offset (README); --at enforces
            # the same. An aware datetime here would crash the report when compared with --at.
            raise LoadError(
                f"{where}: valid_until must be local time without an offset, got {text!r}"
            )
    _field(raw, "groups", where)  # badges must list their groups
    return Badge(
        badge_id,
        _str(raw, "holder", where),
        _str(raw, "issuer", where),
        _groups(raw, where),
        valid_until,
    )
