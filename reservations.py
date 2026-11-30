from graph import Graph
from places import Places


class Reservations:
    """Occupation of zones and links, turn by turn.

    A zone is counted at turn t if a drone is in it at the end of
    turn t. A link is counted at turn t if a drone moves through it
    during turn t. A link is counted the same way in both directions.
    """

    def __init__(self, graph: Graph) -> None:
        """Create empty tables for the given graph."""
        self.graph = graph
        self._zones: dict[tuple[str, int], int] = {}
        self._links: dict[tuple[str, str, int], int] = {}
        self._last_reserved_turn = 0

    @property
    def last_reserved_turn(self) -> int:
        """Return the latest turn occupied by any planned drone."""
        return self._last_reserved_turn

    def zone_free(self, zone: str, t: int) -> bool:
        """Return True if one more drone fits in the zone at turn t."""
        used = self._zones.get((zone, t), 0)
        return used < self.graph.zone_capacity(zone)

    def link_free(self, a: str, b: str, t: int) -> bool:
        """Return True if one more drone can use the link at turn t."""
        x, y = sorted([a, b])
        used = self._links.get((x, y, t), 0)
        return used < self.graph.link_capacity(a, b)

    def _add_link(self, a: str, b: str, t: int) -> None:
        """Count one drone on the link a-b at turn t."""
        x, y = sorted([a, b])
        key = (x, y, t)
        self._links[key] = self._links.get(key, 0) + 1

    def reserve(self, path: list[str]) -> None:
        """Register the whole path of one drone (one place per turn)."""
        self._last_reserved_turn = max(
            self._last_reserved_turn,
            len(path) - 1
        )
        for t, place in enumerate(path):
            if Places.is_link(place):
                a, b = Places.split_link(place)
                self._add_link(a, b, t)
                continue
            key = (place, t)
            self._zones[key] = self._zones.get(key, 0) + 1
            if t > 0:
                before = path[t - 1]
                if not Places.is_link(before) and before != place:
                    self._add_link(before, place, t)
