class UnsolvableMapError(Exception):
    """Error raised when a map is unsolvable"""

    def __init__(self, reason: str) -> None:
        """Store the cause of the unsolvability"""
        self.reason = reason
        super().__init__(reason)
