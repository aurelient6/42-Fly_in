import heapq
from graph import Graph
from unsolvable_error import UnsolvableMapError


class PathFinder:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self._start: str = graph.start_hub.name
        self._end: str = graph.end_hub.name

    # TODO: supp commentaire
    # Dijkstra donne la durée minimale d'un seul drone sur le chemin le plus court
    # il prend en compte les couts des zones restreintes
    def shortest_path(self) -> tuple[list[str], int]:
        dist: dict[str, int] = {self._start: 0}
        parent: dict[str, str | None] = {self._start: None}
        heap: list[tuple[int, str]] = [(0, self._start)]

        while heap:
            current_cost, current = heapq.heappop(heap)
            if current_cost > dist[current]:
                continue
            if current == self._end:
                break
            for neigh in self.graph.neighbors(current):
                new_cost = current_cost + self.graph.entry_cost(neigh)
                if neigh not in dist or new_cost < dist[neigh]:
                    dist[neigh] = new_cost
                    parent[neigh] = current
                    heapq.heappush(heap, (new_cost, neigh))

        if self._end not in dist:
            raise UnsolvableMapError(
                f"No path between '{self._start}' and '{self._end}'"
            )

        path: list[str] = []
        area: str | None = self._end
        while area is not None:
            path.append(area)
            area = parent[area]
        path.reverse()
        return path, dist[self._end]
