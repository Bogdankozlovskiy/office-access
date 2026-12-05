import json
from datetime import datetime, time

import pytest

from helpers import FIXTURES, door, minimal, room
from office_access.loader import LoadError, building_from_dict, load_building, load_buildings
from office_access.model import Hours
from office_access.resolver import public_rooms


def test_loads_north_tower():
    b = load_building(FIXTURES / "north-tower.json")
    assert len(b.rooms) == 10
    assert len(b.doors) == 11
    assert len(b.badges) == 5


def test_badge_ids_are_case_sensitive():
    b = load_building(FIXTURES / "north-tower.json")
    assert b.badges["ACME-7F3A"].holder == "Jonas Berg"
    assert b.badges["ACME-7f3a"].holder == "Rhea Okafor"


def test_room_ids_are_case_insensitive():
    b = building_from_dict(
        minimal(
            rooms=[room("Lobby"), room("studio")],
            doors=[door("Street", "LOBBY"), door("lobby", "Studio")],
        )
    )
    assert set(b.rooms) == {"lobby", "studio"}
    assert {(d.src, d.dst) for d in b.doors} == {("street", "lobby"), ("lobby", "studio")}


def test_annex_lobby_connects_despite_case_mismatch():
    b = load_building(FIXTURES / "annex.json")
    assert set(public_rooms(b, datetime(2026, 3, 2, 10))) == {"lobby", "studio", "server-room"}


def test_door_to_unknown_room_rejected():
    with pytest.raises(LoadError, match="lobyb"):
        building_from_dict(minimal(doors=[door("street", "lobyb")]))


def test_door_from_unknown_room_rejected():
    with pytest.raises(LoadError, match="cellar"):
        building_from_dict(minimal(doors=[door("street", "lobby"), door("cellar", "lobby")]))


def test_duplicate_room_id_rejected():
    with pytest.raises(LoadError, match="lobby"):
        building_from_dict(minimal(rooms=[room("lobby"), room("lobby")]))


def test_room_ids_differing_only_in_case_are_duplicates():
    with pytest.raises(LoadError, match="duplicate room id 'Lobby'"):
        building_from_dict(minimal(rooms=[room("lobby"), room("Lobby")]))


def test_two_way_defaults_true():
    assert building_from_dict(minimal()).doors[0].two_way is True


def test_hours_parsed():
    b = load_building(FIXTURES / "north-tower.json")
    plant = next(d for d in b.doors if d.id == "lobby-plant")
    assert plant.rule.hours == Hours(time(22), time(6))


def test_empty_hours_rejected():
    rule = {"type": "badge", "groups": ["staff"], "hours": "09:00-09:00"}
    with pytest.raises(LoadError, match="lobby-x"):
        building_from_dict(minimal(doors=[door("street", "lobby", id="lobby-x", rule=rule)]))


def test_duplicate_building_ids_rejected(tmp_path):
    for name in ("one.json", "two.json"):
        (tmp_path / name).write_text(json.dumps(minimal(id="same")), encoding="utf-8")
    with pytest.raises(LoadError, match="same"):
        load_buildings(tmp_path)


def test_load_buildings_sorted_by_id():
    assert [b.id for b in load_buildings(FIXTURES)] == ["annex", "north-tower"]
