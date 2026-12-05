from pathlib import Path

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def room(id: str) -> dict:
    return {"id": id, "name": id.title()}


def door(
    src: str, dst: str, id: str | None = None, rule: dict | None = None, two_way: bool | None = None
) -> dict:
    data = {"id": id or f"{src}-{dst}", "from": src, "to": dst, "rule": rule or {"type": "open"}}
    if two_way is not None:
        data["two_way"] = two_way
    return data


def minimal(**overrides) -> dict:
    data = {
        "id": "b",
        "name": "B",
        "rooms": [room("lobby")],
        "doors": [door("street", "lobby")],
        "badges": [],
    }
    data.update(overrides)
    return data
