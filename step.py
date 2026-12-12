"""Module defining the Step class for drone movement representation."""

from dataclasses import dataclass


@dataclass
class Step:
    """One movement of one drone during one turn.

    turn:       number of the turn (1, 2, 3...).
    source:     zone the drone leaves.
    destination: zone the drone goes to.
    in_transit: True if the drone spends this turn ON the connection
                (first turn of a move toward a restricted zone).
    """

    turn: int
    source: str
    destination: str
    in_transit: bool = False
