"""Small text helpers shared by the menu and the visualizer."""

import pygame


class TextTools:
    """Helpers to make a text fit in a given width."""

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
