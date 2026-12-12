"""Entry point of the Fly-in drone routing project."""

import argparse
import sys

from enter import GetMapsCategories
from parser import Parser
from network import Network
from exception import ParserError, PlannerError
from pathfinding import Planner
from output import print_turns, print_capacity_info
from simulation import Simulation


def parse_args() -> argparse.Namespace:
    """Read the command-line arguments."""
    parser = argparse.ArgumentParser(description="Fly-in drone routing.")

    parser.add_argument(
        "map_file",
        nargs="?",
        default=None,
        help="path of a map file (if omitted, an interactive menu is shown)",
    )

    parser.add_argument(
        "--capacity-info",
        action="store_true",
        help="display zone and connection capacity information",
    )

    return parser.parse_args()


def main() -> None:
    """Select a map, plan every drone and run the simulation."""
    args = parse_args()

    try:
        # Select the map.
        if args.map_file is not None:
            map_file = args.map_file
        else:
            map_file = GetMapsCategories().get_target()

        # Parse and build the network.
        network = Network.build_network(Parser(map_file).network())

        print()

        # Calculate all drone paths.
        plans = Planner(network).plan_all()

        # Display normal movements.
        print_turns(plans)

        # Display capacity information if requested.
        if args.capacity_info:
            print_capacity_info(network, plans)

        # Start graphical simulation.
        Simulation(network, plans).run()

        print()

    except (ParserError, PlannerError, KeyboardInterrupt) as error:
        print(f"{error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
