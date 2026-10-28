from dataclasses import dataclass
from datetime import datetime, time

STREET = "street"


@dataclass(frozen=True)
class Room:
    id: str
    name: str


@dataclass(frozen=True)
class Hours:
    start: time
    end: time


@dataclass(frozen=True)
class Rule:
    kind: str
    groups: frozenset[str] = frozenset()
    hours: Hours | None = None


@dataclass(frozen=True)
class Door:
    id: str
    src: str
    dst: str
    two_way: bool
    rule: Rule


@dataclass(frozen=True)
class Badge:
    id: str
    holder: str
    issuer: str
    groups: frozenset[str]
    valid_until: datetime | None = None


@dataclass
class Building:
    id: str
    name: str
    rooms: dict[str, Room]
    doors: list[Door]
    badges: dict[str, Badge]
