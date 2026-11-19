from collections import deque

from graph import Graph
from places import Places, State
from reservations import Reservations
from unsolvable_error import UnsolvableMapError


class TimePathFinder:
    """Find the fastest path of one drone in (place, turn) space."""

    def __init__(self, graph: Graph) -> None:
        """Store the graph and the start/end names."""
        self.graph = graph
        self._start: str = graph.start_hub.name
        self._end: str = graph.end_hub.name

    def find(self, res: Reservations, max_turn: int) -> list[str]:
        """Return the place of the drone at each turn, from turn 0.

        Args:
            res: Reservations made by the previous drones.
            max_turn: Turn limit.

        Returns:
            One place per turn, e.g. [s, "s-r", r, goal].
            The number of turns is len(result) - 1.

        Raises:
            UnsolvableMapError: If the end is not reached by max_turn.
        """
        first: State = (self._start, 0)
        parent: dict[State, State | None] = {first: None}
        queue: deque[State] = deque([first])
        while queue:
            state = queue.popleft()
            place, t = state
            if place == self._end:
                return self._rebuild(parent, state)
            if t >= max_turn:
                continue
            for nxt in self._next_states(place, t, res):
                if nxt not in parent:
                    parent[nxt] = state
                    queue.append(nxt)
        raise UnsolvableMapError(
            f"End '{self._end}' not reachable within {max_turn} turns"
        )

    def _ordered_neighbors(self, place: str) -> list[str]:
        """Neighbors with priority zones first (tie-break)."""
        def rank(name: str) -> int:
            zone = self.graph.hub(name).metadata.zone
            return 0 if zone == "priority" else 1
        return sorted(self.graph.neighbors(place), key=rank)

    def _next_states(
        self, place: str, t: int, res: Reservations
    ) -> list[State]:
        """List the states reachable in one turn from (place, t)."""
        if Places.is_link(place):
            _, dest = Places.split_link(place)
            if res.zone_free(dest, t + 1):
                return [(dest, t + 1)]
            return []

        result: list[State] = []
        for v in self._ordered_neighbors(place):
            if self.graph.entry_cost(v) == 1:
                if res.zone_free(v, t + 1) and res.link_free(place, v, t + 1):
                    result.append((v, t + 1))
            else:
                # Restricted: on the link at t+1, forced arrival at t+2.
                if res.link_free(place, v, t + 1) and res.zone_free(v, t + 2):
                    result.append((f"{place}-{v}", t + 1))
        if res.zone_free(place, t + 1):
            result.append((place, t + 1))
        return result

    @staticmethod
    def _rebuild(parent: dict[State, State | None], last: State) -> list[str]:
        """Rebuild the list of places from the parent table."""
        places: list[str] = []
        current: State | None = last
        while current is not None:
            places.append(current[0])
            current = parent[current]
        places.reverse()
        return places
