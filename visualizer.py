"""Pygame visualisation of a planned simulation (HUD sci-fi theme)."""

import math
from typing import Optional

import pygame
from pygame.surface import Surface

from error import DisplayError
from graph import Graph
from hud_button import HudButton
from models import Hub
from places import Places
from utils import Utils

Point = tuple[float, float]
Color = tuple[int, int, int]


class Visualizer:
    """Animate the drones of a planned simulation in a tactical HUD window.

    The visualizer only reads the graph and the planned paths
    (paths[i][t] = place of drone i at turn t). It computes nothing.
    """

    WIDTH = 1280
    HEIGHT = 760
    TOP = 120
    BOTTOM = 68
    MARGIN = 60

    BG: Color = (8, 20, 33)
    GRID: Color = (18, 42, 66)
    PANEL_BG: Color = (10, 24, 38)
    PANEL_BORDER: Color = (34, 211, 238)

    CYAN: Color = (34, 211, 238)
    CYAN_LIGHT: Color = (186, 243, 255)
    ORANGE: Color = (245, 130, 32)
    ORANGE_LIGHT: Color = (255, 214, 179)
    MAGENTA: Color = (192, 132, 252)
    MAGENTA_LIGHT: Color = (243, 212, 255)

    LINK: Color = (56, 189, 248)
    LINK_DIM: Color = (30, 58, 82)
    TEXT: Color = (235, 248, 255)
    MUTED: Color = (148, 175, 202)
    DEFAULT_ZONE: Color = (24, 62, 92)
    BLOCKED: Color = (36, 24, 34)
    RESTRICTED: Color = (245, 130, 32)
    PRIORITY: Color = (192, 132, 252)
    COLOR_ALIASES: dict[str, str] = {
        "dark_red": "darkred",
        "dark_green": "darkgreen",
        "dark_blue": "darkblue",
    }

    def __init__(
        self,
        graph: Graph,
        paths: list[list[str]],
        title: str = "",
        back_label: str = "QUIT",
    ) -> None:
        """Store the data and compute the screen layout.

        Args:
            graph: The graph of the map.
            paths: One path (one place per turn) per drone.
            title: Optional title displayed in the HUD and window caption.
            back_label: Label shown on the top-left back/quit button.
        """
        self.graph = graph
        self.paths = paths
        self.title = title
        self.back_label = back_label
        self.width = self.WIDTH
        self.height = self.HEIGHT
        self.total: int = max(len(p) for p in paths) - 1 if paths else 0
        self.turn: int = 0
        self.progress: float = 0.0
        self.playing: bool = True
        self.speed: float = 1.5
        self._hubs: list[Hub] = graph.hubs()
        self._pos: dict[str, Point] = {}
        self._label_w: dict[str, int] = {}
        self._radius: int = 20
        self._drone_r: int = 9
        pygame.font.init()
        self._font_s = self._load_font(
            18, bold=False, candidates=["consolas", "ubuntumono", "arial"]
        )
        self._font_m = self._load_font(
            26, bold=True, candidates=["bahnschrift", "twcen", "arial"]
        )
        self._font_button = self._load_font(
            18, bold=True, candidates=["bahnschrift", "consolas", "arial"]
        )
        self._header_font = self._load_font(
            42, bold=True, candidates=["impact", "bahnschrift", "arialblack"]
        )
        self._back_button = HudButton(
            rect=pygame.Rect(36, 0, 150, 44),
            label=self.back_label,
            accent_color=self.CYAN,
            highlight_color=self.CYAN_LIGHT,
            icon_type="back",
            font=self._font_button,
            chamfer=10,
        )
        self._compute_layout()

    @staticmethod
    def _load_font(
        size: int,
        bold: bool = False,
        candidates: Optional[list[str]] = None,
    ) -> pygame.font.Font:
        """Load a system font matching the HUD style, with fallback."""
        preferred = candidates or ["bahnschrift", "consolas", "arial"]
        for name in preferred:
            matched = pygame.font.match_font(name, bold=bold)
            if matched:
                return pygame.font.Font(matched, size)
        font = pygame.font.Font(None, size)
        font.set_bold(bold)
        return font

    @staticmethod
    def _draw_glow_circle(
        surface: Surface,
        color: Color,
        center: tuple[int, int],
        radius: int,
        alpha: int = 42,
        rings: int = 2,
    ) -> None:
        """Draw soft concentric halo rings around a point."""
        layer = Surface(surface.get_size(), pygame.SRCALPHA)
        for idx in range(1, rings + 1):
            r = radius + idx * 5
            a = max(8, alpha // idx)
            pygame.draw.circle(layer, (*color, a), center, r)
        surface.blit(layer, (0, 0))

    @staticmethod
    def _draw_glow_line(
        surface: Surface,
        color: Color,
        start: Point,
        end: Point,
        width: int,
        alpha: int = 45,
    ) -> None:
        """Draw a subtle neon glow under a link line."""
        layer = Surface(surface.get_size(), pygame.SRCALPHA)
        pygame.draw.line(layer, (*color, alpha), start, end, width + 8)
        pygame.draw.line(layer, (*color, alpha // 2), start, end, width + 14)
        surface.blit(layer, (0, 0))

    def _compute_layout(self) -> None:
        """Convert map coordinates into pixels, fit the window."""
        self._back_button.rect = pygame.Rect(
            36, (self.TOP - 44) // 2, 150, 44
        )
        if not self._hubs:
            self._pos = {}
            self._label_w = {}
            return
        xs = [h.x for h in self._hubs]
        ys = [h.y for h in self._hubs]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        span_x = max(max_x - min_x, 1)
        span_y = max(max_y - min_y, 1)
        avail_w = self.width - 2 * self.MARGIN
        avail_h = self.height - self.TOP - self.BOTTOM - 2 * self.MARGIN
        scale = min(avail_w / span_x, avail_h / span_y, 260.0)
        used_w = (max_x - min_x) * scale
        used_h = (max_y - min_y) * scale
        left = (self.width - used_w) / 2
        top = self.TOP + (self.height - self.TOP - self.BOTTOM - used_h) / 2
        self._pos = {}
        for h in self._hubs:
            px = left + (h.x - min_x) * scale
            py = top + (max_y - h.y) * scale
            self._pos[h.name] = (px, py)
        self._radius = int(max(10, min(36, scale * 0.3)))
        self._drone_r = max(6, int(self._radius * 0.45))
        self._label_w = {}
        for h in self._hubs:
            px, py = self._pos[h.name]
            best = 220.0
            for o in self._hubs:
                if o is h:
                    continue
                ox, oy = self._pos[o.name]
                if abs(oy - py) < 36:
                    best = min(best, abs(ox - px) - 6)
            self._label_w[h.name] = max(30, int(best))

    def _place_point(self, place: str) -> Point:
        """Return the pixel position of a zone, or mid-link in transit."""
        if Places.is_link(place):
            a, b = Places.split_link(place)
            pa, pb = self._pos[a], self._pos[b]
            return ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
        return self._pos[place]

    def _zone_color(self, hub: Hub) -> Color:
        """Return the fill color of a zone (fallback if unknown name)."""
        if hub.metadata.zone == "blocked":
            return self.BLOCKED
        name = hub.metadata.color
        if name is None:
            return self.DEFAULT_ZONE
        try:
            c = pygame.Color(self.COLOR_ALIASES.get(name, name))
        except ValueError:
            return self.DEFAULT_ZONE
        return (c.r, c.g, c.b)

    @staticmethod
    def _drone_color(index: int) -> Color:
        """Return a distinct vibrant color for each drone."""
        c = pygame.Color(0)
        c.hsva = ((index * 53 + 185) % 360, 75, 100, 100)
        return (c.r, c.g, c.b)

    def _occupancy(self) -> dict[str, int]:
        """Count drones in each zone at the current turn."""
        t = min(self.turn, self.total)
        count: dict[str, int] = {}
        for path in self.paths:
            if not path:
                continue
            place = path[min(t, len(path) - 1)]
            if not Places.is_link(place):
                count[place] = count.get(place, 0) + 1
        return count

    def _delivered(self) -> int:
        """Return how many drones have reached the end."""
        t = min(self.turn, self.total)
        return sum(1 for p in self.paths if len(p) - 1 <= t)

    def _visible_drones(self) -> list[tuple[int, Point]]:
        """Return (drone index, pixel position) of undelivered drones."""
        t = min(self.turn, self.total)
        groups: dict[tuple[str, str], list[int]] = {}
        for i, path in enumerate(self.paths):
            if len(path) - 1 <= t:
                continue
            groups.setdefault((path[t], path[t + 1]), []).append(i)
        p = self.progress
        ease = p * p * (3 - 2 * p)
        result: list[tuple[int, Point]] = []
        for (a, b), members in groups.items():
            pa, pb = self._place_point(a), self._place_point(b)
            cx = pa[0] + (pb[0] - pa[0]) * ease
            cy = pa[1] + (pb[1] - pa[1]) * ease
            n = len(members)
            ring = 0.0
            if n > 1:
                ring = min(
                    max(self._radius * 0.6, n * self._drone_r * 0.45),
                    self._radius * 1.8,
                )
            for k, i in enumerate(members):
                ang = 2 * math.pi * k / n
                result.append(
                    (i, (cx + ring * math.cos(ang), cy + ring * math.sin(ang)))
                )
        return result

    def _text(
        self,
        screen: Surface,
        text: str,
        pos: Point,
        font: pygame.font.Font,
        color: Color,
        center: bool = True,
    ) -> None:
        """Draw a text, centered on pos (or with its top-left at pos)."""
        surf = font.render(text, True, color)
        rect = surf.get_rect()
        if center:
            rect.center = (int(pos[0]), int(pos[1]))
        else:
            rect.topleft = (int(pos[0]), int(pos[1]))
        screen.blit(surf, rect)

    def _glow_text(
        self,
        screen: Surface,
        text: str,
        pos: Point,
        font: pygame.font.Font,
        color: Color,
        glow_color: Color,
        center: bool = True,
    ) -> None:
        """Draw text with the menu header's neon glow."""
        text_surf = font.render(text, True, color)
        glow_surf = font.render(text, True, glow_color)
        rect = text_surf.get_rect()
        if center:
            rect.center = (int(pos[0]), int(pos[1]))
        else:
            rect.topleft = (int(pos[0]), int(pos[1]))

        for dx in range(-3, 4, 2):
            for dy in range(-3, 4, 2):
                if dx == 0 and dy == 0:
                    continue
                glow = glow_surf.copy()
                glow.set_alpha(35)
                screen.blit(glow, rect.move(dx, dy))
        screen.blit(text_surf, rect)

    def _draw_grid(self, screen: Surface, step: int = 40) -> None:
        """Draw a subtle tactical background grid."""
        for x in range(0, self.width, step):
            pygame.draw.line(
                screen,
                self.GRID,
                (x, self.TOP),
                (x, self.height - self.BOTTOM),
                1
            )
        for y in range(self.TOP, self.height - self.BOTTOM, step):
            pygame.draw.line(screen, self.GRID, (0, y), (self.width, y), 1)

    def _draw_links(self, screen: Surface) -> None:
        """Draw connections with neon glow; thicker when capacity is larger."""
        for conn in self.graph.connections():
            a = self._pos[conn.left_hub]
            b = self._pos[conn.right_hub]
            dim = any(
                self.graph.hub(n).metadata.zone == "blocked"
                for n in (conn.left_hub, conn.right_hub)
            )
            width = min(2 + 2 * (conn.max_link_capacity - 1), 8)
            line_color = self.LINK_DIM if dim else self.LINK
            if not dim:
                self._draw_glow_line(screen, self.CYAN, a, b, width, alpha=32)
            pygame.draw.line(screen, line_color, a, b, width)
            if conn.max_link_capacity > 1:
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                self._text(
                    screen,
                    f"x{conn.max_link_capacity}",
                    mid,
                    self._font_s,
                    self.CYAN_LIGHT
                )

    def _draw_zone(
        self, screen: Surface, hub: Hub, occ: dict[str, int]
    ) -> None:
        """Draw one zone: fill = color, ring = zone type, label."""
        x, y = self._pos[hub.name]
        center = (int(x), int(y))
        special = hub.role != "hub"
        r = int(self._radius * (1.3 if special else 1.0))
        zone = hub.metadata.zone

        if hub.role == "start_hub":
            self._draw_glow_circle(screen, self.CYAN, center, r, alpha=55)
        elif hub.role == "end_hub":
            self._draw_glow_circle(screen, self.ORANGE, center, r, alpha=55)
        elif zone == "priority":
            self._draw_glow_circle(screen, self.MAGENTA, center, r, alpha=40)

        pygame.draw.circle(screen, self._zone_color(hub), center, r)

        if zone == "restricted":
            ring_color = self.RESTRICTED
            ring_w = 3
        elif zone == "priority":
            ring_color = self.PRIORITY
            ring_w = 3
        else:
            ring_color = self.CYAN_LIGHT
            ring_w = 2
        pygame.draw.circle(screen, ring_color, center, r, ring_w)

        if zone == "blocked":
            d = int(r * 0.6)
            pygame.draw.line(
                screen,
                self.ORANGE,
                (center[0] - d, center[1] - d),
                (center[0] + d, center[1] + d),
                3,
            )
            pygame.draw.line(
                screen,
                self.ORANGE,
                (center[0] - d, center[1] + d),
                (center[0] + d, center[1] - d),
                3,
            )

        if special:
            outer_col = self.CYAN if hub.role == "start_hub" else self.ORANGE
            pygame.draw.circle(screen, outer_col, center, r + 6, 2)
            letter = "S" if hub.role == "start_hub" else "E"
            self._text(screen, letter, (x, y), self._font_m, self.TEXT)

        label = Utils.fit(
            self._font_s, hub.name, self._label_w.get(hub.name, 220)
        )
        self._text(screen, label, (x, y + r + 14), self._font_s, self.TEXT)

        if zone != "blocked" and not special:
            n = occ.get(hub.name, 0)
            cap = hub.metadata.max_drones
            color = self.ORANGE_LIGHT if n >= cap else self.MUTED
            self._text(
                screen,
                f"{n}/{cap}",
                (x, y - r - 12),
                self._font_s,
                color
            )

    def _draw_drones(self, screen: Surface) -> None:
        """Draw the drones (numbered, one color each) with subtle neon halo."""
        for i, (x, y) in self._visible_drones():
            color = self._drone_color(i)
            center = (int(x), int(y))
            self._draw_glow_circle(
                screen, color, center, self._drone_r, alpha=45, rings=1
            )
            pygame.draw.circle(screen, self.TEXT, center, self._drone_r + 2)
            pygame.draw.circle(screen, color, center, self._drone_r)
            if self._drone_r >= 8:
                self._text(screen, str(i + 1), (x, y), self._font_s, self.BG)

    def _draw_hud(self, screen: Surface) -> None:
        """Draw turn, delivered, title, back button, progress, controls."""
        top_bar = pygame.Rect(16, 10, self.width - 32, self.TOP - 22)
        pygame.draw.rect(screen, self.PANEL_BG, top_bar, border_radius=6)
        pygame.draw.rect(
            screen,
            self.PANEL_BORDER,
            top_bar,
            width=1,
            border_radius=6
        )

        done = self._delivered()
        t = min(self.turn, self.total)
        n = len(self.paths)

        turn_label = f"TURN {t} / {self.total}"
        delivered_label = f"DELIVERED {done} / {n}"
        self._glow_text(
            screen,
            turn_label,
            (self.width - 28 - self._header_font.size(turn_label)[0], 22),
            self._header_font,
            self.CYAN_LIGHT,
            self.CYAN,
            center=False,
        )
        self._text(
            screen,
            delivered_label,
            (self.width - 28 - self._font_m.size(delivered_label)[0], 64),
            self._font_m,
            self.MUTED,
            center=False,
        )

        if self.title:
            title = Utils.fit(
                self._header_font, self.title, max(120, self.width - 680)
            )
            self._glow_text(
                screen,
                title,
                (self.width / 2, 38),
                self._header_font,
                self.CYAN_LIGHT,
                self.CYAN,
            )

        if self.turn >= self.total:
            state = "DONE"
            state_col = self.CYAN
        else:
            state = "PLAYING" if self.playing else "PAUSED"
            state_col = self.CYAN_LIGHT if self.playing else self.ORANGE_LIGHT

        self._text(
            screen,
            f"{state}   speed x{self.speed:.2f}",
            (self.width / 2, 72),
            self._font_m,
            state_col,
        )

        self._back_button.update(pygame.mouse.get_pos())
        self._back_button.draw(screen)

        ratio = 1.0 if self.total == 0 else ((t + self.progress) / self.total)
        bar = pygame.Rect(24, self.TOP - 10, self.width - 48, 6)
        pygame.draw.rect(screen, self.LINK_DIM, bar, border_radius=3)
        fill = pygame.Rect(bar.x, bar.y, int(bar.w * min(ratio, 1.0)), bar.h)
        pygame.draw.rect(screen, self.CYAN, fill, border_radius=3)

        bottom_bar = pygame.Rect(
            16,
            self.height - self.BOTTOM + 8,
            self.width - 32,
            self.BOTTOM - 18
        )
        pygame.draw.rect(screen, self.PANEL_BG, bottom_bar, border_radius=6)
        pygame.draw.rect(
            screen, self.PANEL_BORDER, bottom_bar, width=1, border_radius=6
        )

        controls = Utils.fit(
            self._font_s,
            "SPACE play/pause   LEFT/RIGHT step   UP/DOWN speed   "
            "R restart   ESC back",
            bottom_bar.width - 24,
        )
        self._text(
            screen,
            controls,
            (self.width / 2, bottom_bar.centery),
            self._font_s,
            self.MUTED,
        )

    def _draw_tooltip(self, screen: Surface) -> None:
        """Show the full name and details of the hovered zone."""
        mx, my = pygame.mouse.get_pos()
        for hub in self._hubs:
            x, y = self._pos[hub.name]
            if math.hypot(mx - x, my - y) > self._radius * 1.3:
                continue
            if hub.role != "hub":
                cap = "unlimited"
            else:
                cap = str(hub.metadata.max_drones)
            lines = [hub.name, f"{hub.metadata.zone}  |  max {cap}"]
            surfs = [self._font_m.render(s, True, self.TEXT) for s in lines]
            w = max(s.get_width() for s in surfs) + 20
            h = sum(s.get_height() for s in surfs) + 16
            box = pygame.Rect(mx + 14, my + 14, w, h)
            box.clamp_ip(screen.get_rect())
            pygame.draw.rect(screen, self.PANEL_BG, box, border_radius=6)
            pygame.draw.rect(
                screen,
                self.PANEL_BORDER,
                box,
                1,
                border_radius=6
            )
            yy = box.y + 8
            for s in surfs:
                screen.blit(s, (box.x + 10, yy))
                yy += s.get_height()
            return

    def _draw(self, screen: Surface) -> None:
        """Redraw the whole frame."""
        screen.fill(self.BG)
        self._draw_grid(screen)
        occ = self._occupancy()
        self._draw_links(screen)
        for hub in self._hubs:
            self._draw_zone(screen, hub, occ)
        self._draw_drones(screen)
        self._draw_hud(screen)
        self._draw_tooltip(screen)

    def _restart(self) -> None:
        """Go back to turn 0 and play."""
        self.turn = 0
        self.progress = 0.0
        self.playing = True

    def _handle_events(self) -> bool:
        """Process input. Return False when the user wants to quit."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.VIDEORESIZE:
                self.width = max(640, event.w)
                self.height = max(480, event.h)
                self._compute_layout()
                continue
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._back_button.update(event.pos)
                if self._back_button.is_clicked(event):
                    return False
                continue
            if event.type != pygame.KEYDOWN:
                continue
            if event.key in (pygame.K_ESCAPE, pygame.K_q):
                return False
            if event.key == pygame.K_SPACE:
                if self.turn >= self.total:
                    self._restart()
                else:
                    self.playing = not self.playing
            elif event.key == pygame.K_r:
                self._restart()
            elif event.key == pygame.K_RIGHT:
                self.playing = False
                self.progress = 0.0
                self.turn = min(self.total, self.turn + 1)
            elif event.key == pygame.K_LEFT:
                self.playing = False
                self.progress = 0.0
                self.turn = max(0, self.turn - 1)
            elif event.key == pygame.K_UP:
                self.speed = min(8.0, self.speed * 1.25)
            elif event.key == pygame.K_DOWN:
                self.speed = max(0.25, self.speed / 1.25)
        return True

    def _update(self, dt: float) -> None:
        """Advance the animation by dt seconds."""
        if not self.playing or self.total == 0:
            return
        self.progress += dt * self.speed
        while self.progress >= 1.0:
            self.progress -= 1.0
            self.turn += 1
            if self.turn >= self.total:
                self.turn = self.total
                self.progress = 0.0
                self.playing = False
                break

    def run(self, quit_on_exit: bool = True) -> None:
        """Open the window and run the main loop until the user quits.

        Args:
            quit_on_exit: Whether to shut down Pygame when the loop exits.

        Raises:
            DisplayError: If the window cannot be opened.
        """
        try:
            pygame.init()
            icone = pygame.image.load("images/icone.jpg")
            pygame.display.set_icon(icone)
            screen = pygame.display.get_surface()
            if screen is None:
                screen = pygame.display.set_mode(
                    (self.width, self.height), pygame.RESIZABLE
                )
            else:
                self.width, self.height = screen.get_size()
                self._compute_layout()
        except pygame.error as e:
            if quit_on_exit:
                pygame.quit()
            raise DisplayError(f"Cannot open window: {e}") from e
        pygame.display.set_caption(f"Fly-in - {self.title}".strip(" -"))
        clock = pygame.time.Clock()
        try:
            running = True
            while running:
                dt = clock.tick(60) / 1000.0
                running = self._handle_events()
                self._update(dt)
                screen = pygame.display.get_surface()
                if screen is None:
                    break
                self._draw(screen)
                pygame.display.flip()
        finally:
            if quit_on_exit:
                pygame.quit()
