from collections import deque
from datetime import datetime

from office_access.graph import build_adjacency
from office_access.model import STREET, Badge, Building, Door
from office_access.rules import allows

Paths = dict[str, list[str]]


def public_rooms(building: Building, at: datetime) -> Paths:
    return reachable(building, None, at)


def reachable(building: Building, badge: Badge | None, at: datetime) -> Paths:
    return _walk(building, badge, at)


def _walk(building: Building, badge: Badge | None, at: datetime) -> Paths:
    adjacency = build_adjacency(building)
    paths: Paths = {STREET: []}
    queue = deque([STREET])
    while queue:
        node = queue.popleft()
        for door in adjacency.get(node, []):
            if not door.two_way and door.src != node:
                continue  # one-way doors only open from their "from" side
            other = _far_side(door, node)
            if other in paths or not allows(door.rule, badge, at):
                continue
            paths[other] = paths[node] + [door.id]
            queue.append(other)
    del paths[STREET]
    return paths


def _far_side(door: Door, node: str) -> str:
    return door.dst if door.src == node else door.src
