import sys

from error import FileError, ParsingError, UnsolvableMapError
from graph import Graph
from parsing import Parser
from planner import Planner
from unsolvable import FeasibilityChecker


def main() -> None:
    """Parse the map, check it, plan the drones and print the turns."""
    if len(sys.argv) != 2:
        print("Usage: python fly-in.py <map_file>")
        sys.exit(1)
    try:
        map_data = Parser(sys.argv[1]).load_data()
        graph = Graph(map_data)
        FeasibilityChecker(graph).check()
        planner = Planner(graph)
        paths = planner.plan()
    except (ParsingError, FileError, UnsolvableMapError) as e:
        print(f"Error: {e}")
        sys.exit(1)
    for line in planner.to_lines(paths):
        print(line)


if __name__ == "__main__":
    main()
