from datetime import datetime

import pytest

from helpers import FIXTURES, door, room
from office_access.graph import build_adjacency
from office_access.loader import building_from_dict, load_building
from office_access.model import Badge, Building
from office_access.resolver import public_rooms, reachable

WORK = datetime(2026, 3, 2, 10, 0)


def north_tower() -> Building:
    return load_building(FIXTURES / "north-tower.json")


def badge(id: str) -> Badge:
    return north_tower().badges[id]


def test_two_way_door_has_reverse_edge():
    adj = build_adjacency(north_tower())
    assert any(d.id == "street-courtyard" for d in adj["courtyard"])


@pytest.mark.xfail(
    strict=True,
    reason="Contradicts README reachability: vault is behind two badge doors "
    "(courtyard-lobby, lobby-kitchen). Needs a decision from the team, see NOTES.md.",
)
def test_vault_is_public_via_open_kitchen_door():
    """Site policy: a room whose own door is open counts as public. kitchen-vault is open."""
    assert "vault" in public_rooms(north_tower(), WORK)


def test_public_reaches_rooms_behind_open_doors():
    assert set(public_rooms(north_tower(), WORK)) == {"courtyard", "bike-store"}


def test_public_report_is_the_same_at_any_time():
    """Only open doors matter without a badge, and open doors have no hours."""
    b = north_tower()
    expected = public_rooms(b, WORK)
    for hour in (0, 3, 6, 18, 22, 23):
        assert public_rooms(b, datetime(2026, 3, 2, hour, 30)) == expected


def test_one_way_door_cannot_be_entered_backwards():
    b = building_from_dict(
        {
            "id": "ow",
            "name": "OW",
            "rooms": [room("hall")],
            "doors": [door("hall", "street", id="exit", two_way=False)],
            "badges": [],
        }
    )
    assert public_rooms(b, WORK) == {}


def test_one_way_door_works_forwards():
    b = building_from_dict(
        {
            "id": "ow-fwd",
            "name": "OW",
            "rooms": [room("hall")],
            "doors": [door("street", "hall", id="turnstile", two_way=False)],
            "badges": [],
        }
    )
    assert public_rooms(b, WORK) == {"hall": ["turnstile"]}


def test_staff_enter_lobby_through_courtyard_not_fire_exit():
    paths = reachable(north_tower(), badge("HID-1001"), WORK)
    assert paths["lobby"] == ["street-courtyard", "courtyard-lobby"]


def test_results_are_not_shared_between_buildings():
    def one_room(building_id: str, room_id: str) -> Building:
        return building_from_dict(
            {
                "id": building_id,
                "name": building_id,
                "rooms": [room(room_id)],
                "doors": [door("street", room_id)],
                "badges": [],
            }
        )

    assert set(public_rooms(one_room("first", "hall"), WORK)) == {"hall"}
    assert set(public_rooms(one_room("second", "atrium"), WORK)) == {"atrium"}


def test_callers_cannot_corrupt_later_results():
    first = public_rooms(north_tower(), WORK)
    first.clear()
    assert public_rooms(north_tower(), WORK) != {}


def test_staff_reach():
    assert set(reachable(north_tower(), badge("HID-1001"), WORK)) == {
        "courtyard",
        "bike-store",
        "lobby",
        "cafe",
        "office",
        "kitchen",
        "vault",
        "meeting-room",
    }


def test_staff_reaches_vault():
    assert "vault" in reachable(north_tower(), badge("HID-1001"), WORK)


def test_cleaner_by_day_does_not():
    assert "plant-room" not in reachable(north_tower(), badge("HID-3003"), WORK)


def test_cleaner_at_night_reaches_plant_room():
    night = datetime(2026, 3, 2, 23, 30)
    assert "plant-room" in reachable(north_tower(), badge("HID-3003"), night)


def test_it_badge_reaches_server_room():
    assert "server-room" in reachable(north_tower(), badge("ACME-7F3A"), WORK)


def test_cycle_terminates_with_shortest_paths():
    b = building_from_dict(
        {
            "id": "c",
            "name": "C",
            "rooms": [room("a"), room("b"), room("x")],
            "doors": [
                door("street", "a", id="s-a"),
                door("a", "b", id="a-b"),
                door("b", "a", id="b-a"),
                door("a", "x", id="a-x"),
                door("b", "x", id="b-x"),
            ],
            "badges": [],
        }
    )
    visitor = Badge("TEMP-1", "Temp", "hid", frozenset())
    assert reachable(b, visitor, WORK) == {"a": ["s-a"], "b": ["s-a", "a-b"], "x": ["s-a", "a-x"]}
