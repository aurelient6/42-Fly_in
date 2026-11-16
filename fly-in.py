import sys
from error import FileError, ParsingError, UnsolvableMapError
from graph import Graph
from models import Map
from parsing import Parser
from unsolvable import FeasibilityChecker


def main() -> None:
    try:
        map_data: Map = Parser("mapexample.txt").load_data()
        graph = Graph(map_data)
        FeasibilityChecker(graph).check()
    except (ParsingError, FileError, UnsolvableMapError) as e:
        print(f"Error: {e}")
        sys.exit(1)
    print("Map is solvable")


if __name__ == "__main__":
    main()
