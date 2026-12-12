"""Custom exceptions of the project."""


class ParserError(Exception):
    """Raised when the map file is invalid."""

    def __init__(self, line_no: int, message: str) -> None:
        """Create the error with its line number.

        Args:
            line_no: Line of the map file where the error occurs.
            message: Description of the problem.
        """
        super().__init__(f"Line {line_no}: {message}")


class PlannerError(Exception):
    """Raised when no path can be found for a drone."""
