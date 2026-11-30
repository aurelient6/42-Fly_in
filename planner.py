from graph import Graph
from places import Places
from reservations import Reservations
from time_pathfinder import TimePathFinder


class Planner:
    """Plan every drone one after the other, with reservations."""

    def __init__(self, graph: Graph) -> None:
        """Store the graph."""
        self.graph = graph

    def plan(self) -> list[list[str]]:
        """Return one path (one place per turn) for each drone."""
        res = Reservations(self.graph)
        finder = TimePathFinder(self.graph)
        paths: list[list[str]] = []
        for _ in range(self.graph.nb_drones):
            max_turn = (
                res.last_reserved_turn
                + 1
                + 2 * (self.graph.zone_count() - 1)
            )
            path = finder.find(res, max_turn)
            res.reserve(path)
            paths.append(path)
        return paths

    def to_lines(self, paths: list[list[str]]) -> list[str]:
        """Convert the paths into the output format, one line per turn."""
        total = max(len(p) for p in paths)
        lines: list[str] = []
        for t in range(1, total):
            moves: list[str] = []
            for i, path in enumerate(paths):
                if t >= len(path) or path[t] == path[t - 1]:
                    continue
                moves.append(f"D{i + 1}-{self._label(path[t])}")
            lines.append(" ".join(moves))
        return lines

    def _label(self, place: str) -> str:
        """Return the name to print (link name as written in the file)."""
        if Places.is_link(place):
            a, b = Places.split_link(place)
            return self.graph.link_name(a, b)
        return place
