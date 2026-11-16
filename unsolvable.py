from graph import Graph
from unsolvable_error import UnsolvableMapError
from collections import deque


class FeasibilityChecker:
    def __init__(self, graph_data: Graph) -> None:
        self.graph = graph_data

    def _check_start_connected(self) -> None:
        if not self.graph.neighbors(self.graph.start_hub.name):
            raise UnsolvableMapError(
                "Start hub disconnected from all unblocked hubs"
            )

    def _check_end_connected(self) -> None:
        if not self.graph.neighbors(self.graph.end_hub.name):
            raise UnsolvableMapError(
                "End hub disconnected from all unblocked hubs"
            )

    def _check_path_exists(self) -> None:
        start = self.graph.start_hub.name
        end = self.graph.end_hub.name
        queue: deque[str] = deque([start])
        seen: set[str] = {start}
        while queue:
            current = queue.popleft()
            if current == end:
                return
            for neighbor in self.graph.neighbors(current):
                if neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)
        raise UnsolvableMapError(
            "No path between start_hub and end_hub (blocked zones excluded)"
        )

    def check(self) -> None:
        self._check_start_connected()
        self._check_end_connected()
        self._check_path_exists()
