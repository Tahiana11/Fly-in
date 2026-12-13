"""Entry point of the Fly-in drone routing project."""

from enter import GetMapsCategories
from parser import Parser
from network import Network
from exception import ParserError, PlannerError
from pathfinding import Planner
from output import print_turns
from simulation import Simulation
import argparse
import sys


def parse_args() -> argparse.Namespace:
    """Read the command line.

    Returns:
        The namespace with the optional `map_file` path.
    """
    parser = argparse.ArgumentParser(description="Fly-in drone routing.")
    parser.add_argument(
        "map_file",
        nargs="?",
        default=None,
        help="path of a map file (if omitted, an interactive menu is shown)",
    )
    parser.add_argument(
        "--capacity-info",
        action="store_true"
    )
    return parser.parse_args()


def main() -> None:
    """Select a map, plan every drone and run the visual simulation.

    The map comes from the command line, or from the interactive menu
    when no path is given.

    Exits with status 1 if the map is invalid, no path exists or the
    user interrupts the program.
    """
    args = parse_args()
    try:
        if args.map_file is not None:
            map_file = args.map_file
        else:
            map_file = GetMapsCategories().get_target()

        network = Network.build_network(Parser(map_file).network())
        print()
        plans = Planner(network).plan_all()
        print_turns(plans, network if args.capacity_info else None)

        Simulation(network, plans).run()
        print()

    except (ParserError, PlannerError, KeyboardInterrupt) as error:
        print(f"{error}")
        sys.exit(1)


if __name__ == "__main__":
    main()