import sys
from pathlib import Path

from error import DisplayError, FileError, ParsingError, UnsolvableMapError
from graph import Graph
from runner import SimulationRunner
from utils import Utils


def show(graph: Graph, paths: list[list[str]], title: str = "") -> None:
    """Open the graphical view (the text output is already printed)."""
    try:
        from visualizer import Visualizer
    except ImportError:
        print("pygame is not installed: run 'make install'", file=sys.stderr)
        return
    try:
        Visualizer(graph, paths, title=title).run()
    except DisplayError as e:
        print(f"Warning: {e}", file=sys.stderr)


def main() -> None:
    """Run a map given as argument, or the menu on the 'maps' folder."""
    if len(sys.argv) > 2:
        print(
            "Usage: python fly-in.py <map_file> "
            "OR python fly-in.py (maps folder used)",
            file=sys.stderr,
        )
        sys.exit(1)
    if len(sys.argv) == 1:
        folder = Path(__file__).parent / "maps"
        if not folder.is_dir():
            print(
                f"Error: no map given and no 'maps' folder at {folder}",
                file=sys.stderr,
            )
            sys.exit(1)
        try:
            from menu import run_app
        except ImportError:
            print("pygame is not installed: run 'make install'", file=sys.stderr)
            sys.exit(1)
        run_app(folder)
        return
    try:
        graph, planner, paths = SimulationRunner().run(sys.argv[1])
    except (ParsingError, FileError, UnsolvableMapError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    Utils.print_in_color(graph, planner, paths)

    title = Path(sys.argv[1]).stem.upper().replace("_", " ")
    show(graph, paths, title=title)


if __name__ == "__main__":
    main()
