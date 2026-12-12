"""Interactive selection of a map file."""

from pathlib import Path
import sys


class GetMapsCategories:
    """List the maps found in a directory and let the user pick one."""

    def __init__(self, maps_dir: str = "./maps") -> None:
        """Scan the maps directory.

        Args:
            maps_dir: Directory containing one sub-directory per
                category, each holding .txt map files.
        """
        self.maps_dir = Path(maps_dir)
        self.target: list[Path] = []
        self._load_maps()

    def _load_maps(self) -> None:
        """Find and print every map, exit if the directory is missing."""
        if not self.maps_dir.exists():
            print("There is no maps.")
            sys.exit(1)

        index = 0
        loose = sorted(self.maps_dir.glob("*.txt"))
        if loose:
            print("Maps: (root):")
            for f in loose:
                print(f"[{index}] - {f.name}")
                self.target.append(f)
                index += 1
            print()
        for category in sorted(self.maps_dir.iterdir()):
            if not category.is_dir():
                continue
            print(f"Maps: {category.name}:", file=sys.stderr)
            for f in sorted(category.glob("*.txt")):
                print(f"[{index}] - {f.name}", file=sys.stderr)
                self.target.append(f)
                index += 1
            print()

    def get_target(self) -> str:
        """Ask the user to choose a map until the choice is valid.

        Returns:
            The path of the selected map file.
        """
        max_idx = len(self.target) - 1

        if max_idx < 0:
            print("No map files found.")
            sys.exit(1)

        while True:
            try:
                print(
                    f"Please select the valid card between [0-{max_idx}]: ",
                    end="", file=sys.stderr, flush=True
                )
                enter = input()
            except (EOFError, KeyboardInterrupt):
                print()
                sys.exit(1)
            try:
                choose = int(enter)
            except ValueError:
                print(f"Invalid choice: '{enter}' is not a number.")
                continue
            if choose < 0 or choose > max_idx:
                print(
                    f"Invalid choice: enter a number between 0 and "
                    f"{max_idx}."
                )
                continue
            return str(self.target[choose])
