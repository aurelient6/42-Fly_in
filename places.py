State = tuple[str, int]


class Places:
    """Helpers about 'places': a zone name, or a link "a-b" (transit)."""

    @staticmethod
    def is_link(place: str) -> bool:
        """Return True if the place is a connection (in transit).

        Zone names cannot contain a dash, so a dash means a link.
        """
        return "-" in place

    @staticmethod
    def split_link(place: str) -> tuple[str, str]:
        """Split "a-b" into ("a", "b")."""
        a, b = place.split("-")
        return a, b
