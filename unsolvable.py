from graph import Graph
from error import UnsolvableMapError
from collections import deque


class FeasibilityChecker:
    """Check whether a graph has enough basic connectivity to be solvable."""

    def __init__(self, graph_data: Graph) -> None:
        """Initialize the checker with a graph.

        Args:
            graph_data: Graph to validate.
        """
        self.graph = graph_data

    def _check_start_connected(self) -> None:
        """Ensure the start hub has at least one usable neighbor."""
        if not self.graph.neighbors(self.graph.start_hub.name):
            raise UnsolvableMapError(
                "Start hub disconnected from all unblocked hubs"
            )

    def _check_end_connected(self) -> None:
        """Ensure the end hub has at least one usable neighbor."""
        if not self.graph.neighbors(self.graph.end_hub.name):
            raise UnsolvableMapError(
                "End hub disconnected from all unblocked hubs"
            )

    def _check_path_exists(self) -> None:
        """Search for an unblocked path from the start hub to the end hub."""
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
        """Run all graph feasibility checks in order."""
        self._check_start_connected()
        self._check_end_connected()
        self._check_path_exists()
