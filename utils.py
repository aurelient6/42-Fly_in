from graph import Graph
from planner import Planner
import pygame


class Utils:
    """Provide shared terminal and Pygame text helpers."""

    COLORS: dict[str, str] = {
        "green": "\033[92m",
        "blue": "\033[94m",
        "red": "\033[91m",
        "yellow": "\033[93m",
        "black": "\033[90m",
        "magenta": "\033[95m",
        "cyan": "\033[96m",
        "white": "\033[97m",
        "purple": "\033[38;5;129m",
        "brown": "\033[38;5;130m",
        "orange": "\033[38;5;208m",
        "gold": "\033[38;5;220m",
        "maroon": "\033[38;5;52m",
        "violet": "\033[38;5;177m",
        "crimson": "\033[38;5;160m",
        "dark_red": "\033[31m",
        "dark_green": "\033[32m",
        "dark_blue": "\033[34m",
        "pink": "\033[38;5;213m",
        "gray": "\033[37m",
        "RESET": "\033[0m"
    }

    @classmethod
    def print_in_color(
        cls,
        graph: Graph,
        planner: Planner,
        paths: list[list[str]]
    ) -> None:
        """Print planned paths with ANSI colors for colored graph hubs.

        Args:
            graph: Graph containing hub names and metadata colors.
            planner: Planner used to convert paths into printable lines.
            paths: Planned path for each drone.
        """
        hubs_colors = {
            hub.name: hub.metadata.color.lower()
            for hub in graph.hubs()
            if hub.metadata.color
        }
        reset = cls.COLORS["RESET"]

        for line in planner.to_lines(paths):
            for hub_name, color_name in hubs_colors.items():
                if hub_name in line and color_name in cls.COLORS:
                    code = cls.COLORS[color_name]
                    line = line.replace(hub_name, f"{code}{hub_name}{reset}")
            print(line)

    @staticmethod
    def fit(font: pygame.font.Font, text: str, max_width: int) -> str:
        """Return text, shortened with '...' if wider than max_width."""
        if max_width <= 0:
            return ""
        if font.size(text)[0] <= max_width:
            return text
        while text and font.size(text + "...")[0] > max_width:
            text = text[:-1]
        return text + "..."
