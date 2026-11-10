class ParsingError(Exception):
    """Error raised while parsing a map file."""

    def __init__(self, line: int, message: str) -> None:
        """Store the line number and the cause."""
        self.line = line
        self.message = message
        super().__init__(f"line {line}: {message}")
