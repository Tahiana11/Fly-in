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


def print_turns(plans: list[list[Step]]) -> int:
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
    for turn in range(1, last_turn + 1):
        print(" ".join(turns.get(turn, [])))
    return last_turn


def print_capacity_info(network: Network, plans: list[list[Step]]) -> None:
    """Display zone and connection capacity usage for each turn."""
    zone_use: dict[tuple[str, int], int] = defaultdict(int)
    link_use: dict[tuple[frozenset[str], int], int] = defaultdict(int)

    total_turns = max(
        (step.turn for path in plans for step in path),
        default=0
    )

    for path in plans:
        if not path:
            continue

        for turn in range(1, path[0].turn):
            zone_use[(network.start, turn)] += 1

        for i, step in enumerate(path):
            link_key = (frozenset((step.source, step.destination)), step.turn)
            link_use[link_key] += 1

            if step.in_transit:
                continue

            if i + 1 < len(path):
                last_turn = path[i + 1].turn - 1
            else:
                last_turn = total_turns

            for turn in range(step.turn, last_turn + 1):
                zone_use[(step.destination, turn)] += 1

    print("\nCapacity information:")

    for turn in range(1, total_turns + 1):
        print(f"\nTurn {turn}:")

        print("  Zones:")
        for zone in network.zones.values():
            count = zone_use[(zone.name, turn)]

            if zone.is_start or zone.is_end:
                capacity = "unlimited"
            else:
                capacity = str(zone.max_drones)

            print(f"    {zone.name}: " f"{count}/{capacity} drones")

        print("  Connections:")
        for link in network.links.values():
            key = (frozenset((link.a, link.b)), turn)
            count = link_use[key]

            print(f"    {link.a}-{link.b}: " f"{count}/{link.capacity} drones")
