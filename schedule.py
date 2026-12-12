"""Reservation table used to avoid conflicts between drones."""

from network import Zone, Link
from step import Step


class Reservations:
    """Remember who uses which zone / link at which turn.

    zone_use[(zone, turn)] = number of drones IN the zone at the end of turn.
    link_use[({a, b}, turn)] = number of drones ON the link during turn.
    """

    def __init__(self) -> None:
        """Create empty reservation tables."""
        self.zone_use: dict[tuple[str, int], int] = {}
        self.link_use: dict[tuple[frozenset[str], int], int] = {}

    def zone_free(self, zone: Zone, turn: int) -> bool:
        """Tell if a drone can be in a zone at a given turn.

        Args:
            zone: Zone to check.
            turn: Turn number.

        Returns:
            True if the zone still has room at that turn.
        """
        count = self.zone_use.get((zone.name, turn), 0)
        return zone.has_room(count)

    def link_free(self, link: Link, turn: int) -> bool:
        """Tell if a drone can use a link during a given turn.

        Args:
            link: Link to check.
            turn: Turn number.

        Returns:
            True if the link capacity is not reached at that turn.
        """
        key = (frozenset((link.a, link.b)), turn)
        return self.link_use.get(key, 0) < link.capacity

    def book(self, path: list[Step]) -> None:
        """Reserve everything a drone uses while following a path.

        Args:
            path: Steps of the drone, in chronological order.
        """
        for i, step in enumerate(path):
            link_key = (frozenset((step.source, step.destination)), step.turn)
            self.link_use[link_key] = self.link_use.get(link_key, 0) + 1

            if step.in_transit:
                continue

            if i + 1 < len(path):
                last = path[i + 1].turn - 1
            else:
                last = step.turn
            for turn in range(step.turn, last + 1):
                zkey = (step.destination, turn)
                self.zone_use[zkey] = self.zone_use.get(zkey, 0) + 1
