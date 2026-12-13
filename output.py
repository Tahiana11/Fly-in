"""Formatting of the drone moves for the standard output."""

from collections import defaultdict
from step import Step
from network import Network


def group_by_turn(plans: list[list[Step]]) -> dict[int, list[str]]:
    """Group the moves of all drones by turn.

    Args:
        plans: plans[i] is the list of Step of drone i
            (i = drone id, from 0 to n-1).

    Returns:
        A dict {turn: ["D1-roof1", "D2-corridorA", ...]}.
    """
    turns: dict[int, list[str]] = defaultdict(list)

    for drone_id, path in enumerate(plans):
        for step in path:
            if step.in_transit:
                token = f"D{drone_id + 1}-{step.source}-{step.destination}"
            else:
                token = f"D{drone_id + 1}-{step.destination}"
            turns[step.turn].append(token)
    return turns


def capacity_usage(
    network: Network, plans: list[list[Step]]
) -> dict[int, tuple[dict[str, int], dict[frozenset[str], int]]]:
    """Count the drones in each zone and on each link, for every turn.

    A zone is counted if a drone is in it at the end of the turn. A link is
    counted if a drone uses it during the turn (same rule as Reservations).

    Args:
        network: Network that gives the start zone.
        plans: plans[i] is the list of Step of drone i.

    Returns:
        A dict {turn: (zone_count, link_count)}.
    """
    last_turn = max((s.turn for p in plans for s in p), default=0)
    usage: dict[int, tuple[dict[str, int], dict[frozenset[str], int]]] = {
        t: ({}, {}) for t in range(1, last_turn + 1)
    }
    for path in plans:
        by_turn = {step.turn: step for step in path}
        position: str | None = network.start
        for turn in range(1, last_turn + 1):
            zones, links = usage[turn]
            step = by_turn.get(turn)
            if step is not None:
                key = frozenset((step.source, step.destination))
                links[key] = links.get(key, 0) + 1
                position = None if step.in_transit else step.destination
            if position is not None:
                zones[position] = zones.get(position, 0) + 1
    return usage

def print_turns(plans: list[list[Step]], network: Network | None = None) -> int:
    """Print one line per turn.

    Args:
        plans: plans[i] is the list of Step of drone i.

    Returns:
        The total number of turns.
    """
    turns = group_by_turn(plans)
    if not turns:
        return 0

    last_turn = max(turns)
    usage = capacity_usage(network, plans) if network else {}
    for turn in range(1, last_turn + 1):
        print(" ".join(turns.get(turn, [])))
        if network is not None:
            zones, links = usage[turn]
            for name, count in zones.items():
                zone = network.get_zone(name)
                limit = "inf" if zone.is_start or zone.is_end \
                    else zone.max_drones
                print(f"  Zone {name}: {count}/{limit} drones")
            for key, count in links.items():
                link = network.get_link(*key)
                print(
                    f"  Connection {link.a}-{link.b}: "
                    f"{count}/{link.capacity} capacity used"
                )
    return last_turn
