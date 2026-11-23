from graph import Graph
from parsing import Parser
from planner import Planner
from unsolvable import FeasibilityChecker


class SimulationRunner:
    """Run the whole pipeline on one map file."""

    def run(self, path: str) -> tuple[Graph, Planner, list[list[str]]]:
        """Parse, check and plan a map.

        Raises:
            ParsingError, FileError, UnsolvableMapError: on bad input.
        """
        map_data = Parser(path).load_data()
        graph = Graph(map_data)
        FeasibilityChecker(graph).check()
        planner = Planner(graph)
        return graph, planner, planner.plan()
