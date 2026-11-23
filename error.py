class ParsingError(Exception):
    """Error raised while parsing a map file."""

    def __init__(self, line: int, message: str) -> None:
        """Store the line number and the cause."""
        self.line = line
        self.message = message
        super().__init__(f"line {line}: {message}")


class UnsolvableMapError(Exception):
    """Error raised when a map is unsolvable"""

    def __init__(self, reason: str) -> None:
        """Store the cause of the unsolvability"""
        self.reason = reason
        super().__init__(reason)


class FileError(Exception):
    """Error raised about file opening and content"""

    def __init__(self, message: str) -> None:
        """Store the cause."""
        self.message = message
        super().__init__(f"{message}")


class DisplayError(Exception):
    """Error raised when the graphical window cannot be opened."""

    def __init__(self, message: str) -> None:
        """Store the cause."""
        self.message = message
        super().__init__(f"{message}")
