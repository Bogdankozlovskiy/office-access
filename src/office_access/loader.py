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
    with path.open(encoding="utf-8") as handle:
        return building_from_dict(json.load(handle))


def building_from_dict(data: dict[str, Any]) -> Building:
    rooms: dict[str, Room] = {}
    for raw in data["rooms"]:
        room_id = _room_id(raw["id"])
        if room_id in rooms:
            raise LoadError(f"duplicate room id {raw['id']!r} (room ids are case-insensitive)")
        rooms[room_id] = Room(room_id, raw["name"])

    doors = [_door(raw) for raw in data["doors"]]
    for door in doors:
        for end in (door.src, door.dst):
            if end != STREET and end not in rooms:
                raise LoadError(f"door {door.id!r} leads to unknown room {end!r}")

    badges: dict[str, Badge] = {}
    for raw in data["badges"]:
        if raw["id"] in badges:
            raise LoadError(f"duplicate badge id {raw['id']!r}")
        badges[raw["id"]] = _badge(raw)

    return Building(data["id"], data["name"], rooms, doors, badges)


def _room_id(raw: str) -> str:
    """Room ids (and "street") are case-insensitive, so store them lower-cased.

    Badge ids are deliberately NOT normalised: they are case-sensitive (see README).
    """
    return raw.casefold()


def _door(raw: dict[str, Any]) -> Door:
    return Door(
        raw["id"],
        _room_id(raw["from"]),
        _room_id(raw["to"]),
        raw.get("two_way", True),
        _rule(raw["rule"], raw["id"]),
    )


def _rule(raw: dict[str, Any], door_id: str) -> Rule:
    kind = raw["type"]
    if kind not in RULE_KINDS:
        raise LoadError(f"door {door_id!r} has unknown rule type {kind!r}")
    if kind == "open":
        return Rule("open")
    hours = _hours(raw["hours"], door_id) if "hours" in raw else None
    return Rule("badge", frozenset(raw.get("groups", [])), hours)


def _hours(raw: str, door_id: str) -> Hours:
    start_text, _, end_text = raw.partition("-")
    hours = Hours(time.fromisoformat(start_text), time.fromisoformat(end_text))
    if hours.start == hours.end:
        raise LoadError(f"door {door_id!r} has empty hours {raw!r}")
    return hours


def _badge(raw: dict[str, Any]) -> Badge:
    valid_until = datetime.fromisoformat(raw["valid_until"]) if "valid_until" in raw else None
    return Badge(raw["id"], raw["holder"], raw["issuer"], frozenset(raw["groups"]), valid_until)
