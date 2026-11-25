import argparse
import sys
from pathlib import Path

from error import DisplayError, FileError, ParsingError, UnsolvableMapError
from graph import Graph
from runner import SimulationRunner
from utils import Utils


def show(graph: Graph, paths: list[list[str]], title: str = "") -> None:
    """Open the graphical view"""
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
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "map_file",
        nargs="?",
        help="Carte à exécuter (sans argument, ouvre le menu)",
    )
    parser.add_argument(
        "--terminal",
        action="store_true",
        help="Affiche le résultat de la simulation dans le terminal",
    )
    args = parser.parse_args()
    if args.map_file is None:
        folder = Path(__file__).parent / "maps"
        if not folder.is_dir():
            print(
                f"Error: no map given and no 'maps' folder at {folder}",
                file=sys.stderr,
            )
            sys.exit(1)
        try:
            from menu import App
        except ImportError:
            print(
                "pygame is not installed: run 'make install'",
                file=sys.stderr,
            )
            sys.exit(1)
        App(folder, terminal_output=args.terminal).run()
        return
    try:
        graph, planner, paths = SimulationRunner().run(args.map_file)
    except (ParsingError, FileError, UnsolvableMapError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    if args.terminal:
        Utils.print_in_color(graph, planner, paths)

    title = Path(args.map_file).stem.upper().replace("_", " ")
    show(graph, paths, title=title)


if __name__ == "__main__":
    main()
