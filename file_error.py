class FileError(Exception):
    """Error raised about file opening and content"""

    def __init__(self, message: str) -> None:
        """Store the cause."""
        self.message = message
        super().__init__(f"{message}")
