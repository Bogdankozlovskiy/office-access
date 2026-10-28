from collections import deque
from datetime import datetime

from office_access.graph import build_adjacency
from office_access.model import STREET, Badge, Building, Door
from office_access.rules import allows

Paths = dict[str, list[str]]

_cache: dict[tuple[str | None, datetime], Paths] = {}


def public_rooms(building: Building, at: datetime) -> Paths:
    return reachable(building, None, at)


def reachable(building: Building, badge: Badge | None, at: datetime) -> Paths:
    key = (badge.id if badge else None, at)
    if key not in _cache:
        _cache[key] = _walk(building, badge, at)
    return _cache[key]


def _walk(building: Building, badge: Badge | None, at: datetime) -> Paths:
    adjacency = build_adjacency(building)
    paths: Paths = {STREET: []}
    queue = deque([STREET])
    while queue:
        node = queue.popleft()
        for door in adjacency.get(node, []):
            other = _far_side(door, node)
            if other in paths or not allows(door.rule, badge, at):
                continue
            paths[other] = paths[node] + [door.id]
            queue.append(other)
    del paths[STREET]
    return paths


def _far_side(door: Door, node: str) -> str:
    return door.dst if door.src == node else door.src
