"""Reusable HUD-style button."""

import pygame
from pygame.rect import Rect
from pygame.surface import Surface


class HudButton:
    """Interactive button with the futuristic HUD style."""

    COLOR_WHITE = (235, 248, 255)

    @staticmethod
    def get_chamfered_points(
        rect: Rect, chamfer: int = 16
    ) -> list[tuple[int, int]]:
        """Return the vertices of a rectangle with clipped corners."""
        x, y, w, h = rect.x, rect.y, rect.width, rect.height
        return [
            (x + chamfer, y),
            (x + w - chamfer, y),
            (x + w, y + chamfer),
            (x + w, y + h - chamfer),
            (x + w - chamfer, y + h),
            (x + chamfer, y + h),
            (x, y + h - chamfer),
            (x, y + chamfer),
        ]

    def __init__(
        self,
        rect: Rect,
        label: str,
        accent_color: tuple[int, int, int],
        highlight_color: tuple[int, int, int],
        icon_type: str | None,
        font: pygame.font.Font,
        chamfer: int = 16,
    ) -> None:
        self.rect = rect
        self.label = label
        self.accent_color = accent_color
        self.highlight_color = highlight_color
        self.icon_type = icon_type
        self.font = font
        self.chamfer = chamfer
        self.is_hovered = False

    def update(self, mouse_pos: tuple[int, int]) -> None:
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def is_clicked(self, event: pygame.event.Event) -> bool:
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.is_hovered
        )

    def draw(self, surface: Surface) -> None:
        draw_rect = self.rect.inflate(8, 6) if self.is_hovered else self.rect
        points = self.get_chamfered_points(draw_rect, chamfer=self.chamfer)
        btn_layer = Surface(surface.get_size(), pygame.SRCALPHA)

        glow_alpha = 90 if self.is_hovered else 45
        for offset in (8, 4):
            outer_pts = self.get_chamfered_points(
                draw_rect.inflate(offset * 2, offset * 2), self.chamfer + 2
            )
            pygame.draw.polygon(
                btn_layer, (
                    *self.accent_color,
                    glow_alpha // 2),
                outer_pts,
                width=3
            )

        bg_alpha = 155 if self.is_hovered else 100
        r, g, b = self.accent_color
        pygame.draw.polygon(
            btn_layer,
            (r // 4, g // 4, b // 4, bg_alpha),
            points
        )
        if self.is_hovered:
            border_color = self.highlight_color
        else:
            border_color = self.accent_color
        pygame.draw.polygon(btn_layer, (*border_color, 240), points, width=3)

        inner_pts = self.get_chamfered_points(
            draw_rect.inflate(-10, -10), chamfer=max(6, self.chamfer - 4)
        )
        pygame.draw.polygon(
            btn_layer,
            (*self.accent_color, 130),
            inner_pts,
            width=1
        )
        surface.blit(btn_layer, (0, 0))

        icon_offset = 0
        if self.icon_type is not None:
            icon_x = draw_rect.x + 38
            icon_y = draw_rect.centery
            icon_offset = 16
            if self.icon_type == "play":
                tri = [
                    (icon_x - 7, icon_y - 11),
                    (icon_x - 7, icon_y + 11),
                    (icon_x + 12, icon_y),
                ]
                pygame.draw.polygon(surface, self.COLOR_WHITE, tri)
            elif self.icon_type == "power":
                pygame.draw.circle(
                    surface,
                    self.COLOR_WHITE,
                    (icon_x, icon_y + 1),
                    10,
                    width=2
                )
                pygame.draw.line(
                    surface,
                    self.COLOR_WHITE,
                    (icon_x, icon_y - 12),
                    (icon_x, icon_y - 1),
                    width=3,
                )
            elif self.icon_type == "back":
                arr = [
                    (icon_x + 6, icon_y - 8),
                    (icon_x - 6, icon_y),
                    (icon_x + 6, icon_y + 8),
                ]
                pygame.draw.lines(
                    surface,
                    self.COLOR_WHITE,
                    False,
                    arr,
                    width=3
                )

        text_surf = self.font.render(self.label, True, self.COLOR_WHITE)
        text_rect = text_surf.get_rect(
            center=(draw_rect.centerx + icon_offset, draw_rect.centery)
        )
        surface.blit(text_surf, text_rect)
