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


def test_open_door_with_hours_rejected():
    """Open doors have no hours: silently dropping them would leave the door open all night."""
    rule = {"type": "open", "hours": "08:00-18:00"}
    with pytest.raises(LoadError, match="street-lobby.*hours"):
        building_from_dict(minimal(doors=[door("street", "lobby", id="street-lobby", rule=rule)]))


def test_open_door_with_groups_rejected():
    rule = {"type": "open", "groups": ["staff"]}
    with pytest.raises(LoadError, match="street-lobby.*groups"):
        building_from_dict(minimal(doors=[door("street", "lobby", id="street-lobby", rule=rule)]))


def test_badge_door_without_groups_rejected():
    """A badge door with no groups opens for no badge at all: almost certainly a mistake."""
    rule = {"type": "badge", "hours": "08:00-18:00"}
    with pytest.raises(LoadError, match="lobby-x.*groups"):
        building_from_dict(minimal(doors=[door("street", "lobby", id="lobby-x", rule=rule)]))


def test_badge_door_with_empty_groups_rejected():
    rule = {"type": "badge", "groups": []}
    with pytest.raises(LoadError, match="lobby-x.*groups"):
        building_from_dict(minimal(doors=[door("street", "lobby", id="lobby-x", rule=rule)]))


def test_room_named_street_rejected():
    """'street' is the public space outside; a room with that id would merge with it."""
    with pytest.raises(LoadError, match="street"):
        building_from_dict(minimal(rooms=[room("lobby"), room("street")]))


def test_room_named_street_in_other_case_rejected():
    with pytest.raises(LoadError, match="Street"):
        building_from_dict(minimal(rooms=[room("lobby"), room("Street")]))


def test_valid_until_with_offset_rejected():
    """README: times are the building's local time without an offset (as --at already enforces).
    An offset used to load and then crash the report comparing aware and naive datetimes."""
    badge = {
        "id": "HID-1",
        "holder": "A",
        "issuer": "hid",
        "groups": ["staff"],
        "valid_until": "2027-01-01T00:00:00+01:00",
    }
    with pytest.raises(LoadError, match="HID-1.*offset"):
        building_from_dict(minimal(badges=[badge]))


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"rooms": "lobby"}, "'rooms' must be a list"),
        ({"rooms": None}, "'rooms' must be a list"),
        ({"rooms": ["lobby"]}, "rooms\\[0\\] must be an object"),
        ({"rooms": [{"id": 7, "name": "Lobby"}]}, "'id' must be a string"),
        ({"doors": [door("street", "lobby", two_way="no")]}, "'two_way' must be true or false"),
        ({"doors": [door("street", "lobby", rule="open")]}, "'rule' must be an object"),
        (
            {"doors": [door("street", "lobby", rule={"type": "badge", "groups": "staff"})]},
            "'groups' must be a list of strings",
        ),
        (
            {"badges": [{"id": "B", "holder": "A", "issuer": "hid", "groups": "staff"}]},
            "'groups' must be a list of strings",
        ),
    ],
)
def test_wrong_shape_is_a_load_error(overrides, message):
    """Wrong JSON types used to end in a TypeError traceback (or, for "groups": "staff",
    silently become the groups {'s', 't', 'a', 'f'})."""
    with pytest.raises(LoadError, match=message):
        building_from_dict(minimal(**overrides))


def test_missing_field_is_a_load_error():
    data = minimal()
    del data["rooms"]
    with pytest.raises(LoadError, match="missing field 'rooms'"):
        building_from_dict(data)


def test_bad_time_formats_are_load_errors():
    rule = {"type": "badge", "groups": ["staff"], "hours": "8-18"}
    with pytest.raises(LoadError, match="lobby-x.*hours"):
        building_from_dict(minimal(doors=[door("street", "lobby", id="lobby-x", rule=rule)]))
    badge = {"id": "B", "holder": "A", "issuer": "hid", "groups": ["s"], "valid_until": "soon"}
    with pytest.raises(LoadError, match="'B'.*valid_until"):
        building_from_dict(minimal(badges=[badge]))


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


def test_load_errors_name_the_file(tmp_path):
    (tmp_path / "good.json").write_text(json.dumps(minimal(id="good")), encoding="utf-8")
    bad = minimal(id="bad", doors=[door("street", "lobyb")])
    (tmp_path / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(LoadError, match="bad.json: door .* unknown room 'lobyb'"):
        load_buildings(tmp_path)


def test_invalid_json_is_a_load_error_naming_the_file(tmp_path):
    (tmp_path / "broken.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(LoadError, match="broken.json: invalid JSON"):
        load_buildings(tmp_path)


def test_load_buildings_sorted_by_id():
    assert [b.id for b in load_buildings(FIXTURES)] == ["annex", "north-tower"]
