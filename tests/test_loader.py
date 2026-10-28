from datetime import time

import pytest

from helpers import FIXTURES, door, minimal
from office_access.loader import LoadError, building_from_dict, load_building, load_buildings
from office_access.model import Hours


def test_loads_north_tower():
    b = load_building(FIXTURES / "north-tower.json")
    assert len(b.rooms) == 10
    assert len(b.doors) == 11
    assert len(b.badges) == 5


def test_badge_ids_are_case_sensitive():
    b = load_building(FIXTURES / "north-tower.json")
    assert b.badges["ACME-7F3A"].holder == "Jonas Berg"
    assert b.badges["ACME-7f3a"].holder == "Rhea Okafor"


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


def test_load_buildings_sorted_by_id():
    assert [b.id for b in load_buildings(FIXTURES)] == ["annex", "north-tower"]
