from collections import defaultdict

from office_access.model import Building, Door

Adjacency = dict[str, list[Door]]


def build_adjacency(building: Building) -> Adjacency:
    adjacency: Adjacency = defaultdict(list)
    for door in building.doors:
        adjacency[door.src].append(door)
        adjacency[door.dst].append(door)
    return dict(adjacency)
