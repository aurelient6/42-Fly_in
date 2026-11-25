"""Pygame menu: choose a map, run it, come back to the menu."""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import pygame

from error import DisplayError, FileError, ParsingError, UnsolvableMapError
from hud_button import HudButton
from runner import SimulationRunner
from utils import Utils
from visualizer import Visualizer

Color = tuple[int, int, int]


class MenuTheme:
    """Constants, fonts and background of the menu."""

    WIDTH = 1280
    HEIGHT = 720
    FPS = 60
    CARD_H = 88
    CARD_GAP = 14
    BG_IMAGE = Path(__file__).parent / "background.jpg"
    ICON_IMAGE = Path(__file__).parent / "icone.jpg"

    BG_FALLBACK: Color = (8, 20, 33)
    CYAN: Color = (34, 211, 238)
    CYAN_LIGHT: Color = (186, 243, 255)
    ORANGE: Color = (245, 130, 32)
    ORANGE_LIGHT: Color = (255, 214, 179)
    MAGENTA: Color = (192, 132, 252)
    MAGENTA_LIGHT: Color = (243, 212, 255)
    WHITE: Color = (235, 248, 255)
    MUTED: Color = (148, 175, 202)
    ERROR: Color = (255, 110, 110)

    PALETTE: list[tuple[Color, Color]] = [
        (CYAN, CYAN_LIGHT),
        (ORANGE, ORANGE_LIGHT),
        (MAGENTA, MAGENTA_LIGHT),
    ]
    ORDER: dict[str, int] = {"easy": 0, "medium": 1, "hard": 2}

    DEFAULT_FONTS = [
        "bahnschrift", "agencyfb", "ocraextended", "consolas",
        "ubuntumono", "twcen", "arial",
    ]

    @staticmethod
    def load_font(
        size: int,
        bold: bool = False,
        candidates: list[str] | None = None,
    ) -> pygame.font.Font:
        """Load the first available font, else the Pygame default.

        Args:
            size: Font size in pixels.
            bold: Whether to load a bold font.
            candidates: Font names to try, in priority order.

        Returns:
            The matched font or a system fallback.
        """
        for name in candidates or MenuTheme.DEFAULT_FONTS:
            matched = pygame.font.match_font(name, bold=bold)
            if matched:
                return pygame.font.Font(matched, size)
        return pygame.font.SysFont(None, size, bold=bold)

    @staticmethod
    def load_background(width: int, height: int) -> pygame.Surface | None:
        """Load and resize the background image, or return None."""
        if not MenuTheme.BG_IMAGE.exists():
            return None
        raw = pygame.image.load(str(MenuTheme.BG_IMAGE)).convert()
        return pygame.transform.smoothscale(raw, (width, height))


class DrawUtils:
    """Small drawing helpers."""

    @staticmethod
    def glow_text(
        surface: pygame.Surface,
        text: str,
        font: pygame.font.Font,
        main_color: Color,
        glow_color: Color,
        center: tuple[int, int],
        glow_radius: int = 4,
    ) -> pygame.Rect:
        """Draw a text with a neon halo and return its rectangle."""
        text_surf = font.render(text, True, main_color)
        glow_surf = font.render(text, True, glow_color)
        rect = text_surf.get_rect(center=center)
        for dx in range(-glow_radius, glow_radius + 1, 2):
            for dy in range(-glow_radius, glow_radius + 1, 2):
                if dx == 0 and dy == 0:
                    continue
                temp = glow_surf.copy()
                temp.set_alpha(35)
                surface.blit(temp, rect.move(dx, dy))
        surface.blit(text_surf, rect)
        return rect

    @staticmethod
    def target_brackets(
        surface: pygame.Surface,
        rect: pygame.Rect,
        color: Color,
        arm: int = 12,
        thickness: int = 2,
    ) -> None:
        """Draw targeting brackets around a rectangle."""
        x, y, w, h = rect.x, rect.y, rect.width, rect.height
        corners = [
            ((x, y), 1, 1),
            ((x + w, y), -1, 1),
            ((x, y + h), 1, -1),
            ((x + w, y + h), -1, -1),
        ]
        for (cx, cy), sx, sy in corners:
            pygame.draw.line(
                surface, color, (cx, cy), (cx + sx * arm, cy), thickness
            )
            pygame.draw.line(
                surface, color, (cx, cy), (cx, cy + sy * arm), thickness
            )


@dataclass(frozen=True)
class MapMission:
    """A playable map in a sector."""

    world: str
    code: str
    title: str
    path: Path
    summary: str = "READY FOR DEPLOYMENT"


@dataclass(frozen=True)
class WorldSector:
    """A category (sub-folder) containing maps."""

    name: str
    tag: str
    accent: Color
    highlight: Color
    missions: list[MapMission]


class MapCatalog:
    """Scan a folder and build the sectors shown in the menu."""

    @staticmethod
    def _missions(world: str, files: list[Path]) -> list[MapMission]:
        """Build the missions of one category, in sorted order."""
        return [
            MapMission(
                world=world,
                code=f"MAP {i + 1:02d}",
                title=f.stem.upper().replace("_", " "),
                path=f,
            )
            for i, f in enumerate(sorted(files))
        ]

    @staticmethod
    def build(folder: Path) -> list[WorldSector]:
        """One sector per sub-folder, loose .txt files in OTHERS.

        Returns:
            The sectors, or an empty list for an invalid folder.
        """
        if not folder.is_dir():
            return []
        groups: list[tuple[str, list[Path]]] = []
        subdirs = sorted(
            (d for d in folder.iterdir() if d.is_dir()),
            key=lambda d: (
                MenuTheme.ORDER.get(d.name.lower(), 99), d.name.lower()
            ),
        )
        for d in subdirs:
            files = list(d.glob("*.txt"))
            if files:
                groups.append((d.name.upper(), files))
        loose = list(folder.glob("*.txt"))
        if loose:
            groups.append(("OTHERS", loose))
        sectors: list[WorldSector] = []
        palette = MenuTheme.PALETTE
        for i, (name, files) in enumerate(groups):
            accent, highlight = palette[i % len(palette)]
            sectors.append(WorldSector(
                name=name,
                tag=f"SECTOR {i + 1:02d}",
                accent=accent,
                highlight=highlight,
                missions=MapCatalog._missions(name, files),
            ))
        return sectors


class MissionCard:
    """A selectable map card."""

    def __init__(
        self,
        rect: pygame.Rect,
        mission: MapMission,
        accent: Color,
        highlight: Color,
        code_font: pygame.font.Font,
        title_font: pygame.font.Font,
        meta_font: pygame.font.Font,
    ) -> None:
        """Store the geometry, the mission and the fonts."""
        self.rect = rect
        self.mission = mission
        self.accent = accent
        self.highlight = highlight
        self.code_font = code_font
        self.title_font = title_font
        self.meta_font = meta_font
        self.is_hovered = False
        self.exists = mission.path.exists()

    def update(self, mouse_pos: tuple[int, int]) -> None:
        """Update the hover state from the mouse position."""
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def is_clicked(self, event: pygame.event.Event) -> bool:
        """Return True if this card got a left click."""
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.is_hovered
        )

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the card and its mission details."""
        hov = self.is_hovered
        draw_rect = self.rect.inflate(6, 4) if hov else self.rect
        points = HudButton.get_chamfered_points(draw_rect, chamfer=12)
        layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        r, g, b = self.accent
        pygame.draw.polygon(
            layer, (r // 5, g // 5, b // 5, 165 if hov else 105), points
        )
        border = self.highlight if hov else self.accent
        pygame.draw.polygon(
            layer, (*border, 235 if hov else 170), points, width=2
        )
        bar = pygame.Rect(
            draw_rect.x + 8, draw_rect.y + 12, 4,
            max(4, draw_rect.height - 24),
        )
        pygame.draw.rect(layer, (*border, 240), bar, border_radius=2)
        surface.blit(layer, (0, 0))

        text_x = draw_rect.x + 24
        max_w = draw_rect.width - 24 - 14
        tag = "FILE OK" if self.exists else "NO FILE"
        code = Utils.fit(self.code_font, self.mission.code, max_w)
        title = Utils.fit(self.title_font, self.mission.title, max_w)
        meta = Utils.fit(
            self.meta_font, f"{self.mission.summary}  •  {tag}", max_w
        )
        surface.blit(
            self.code_font.render(code, True, border),
            (text_x, draw_rect.y + 12),
        )
        surface.blit(
            self.title_font.render(title, True, MenuTheme.WHITE),
            (text_x, draw_rect.y + 34),
        )
        surface.blit(
            self.meta_font.render(meta, True, MenuTheme.MUTED),
            (text_x, draw_rect.y + 62),
        )
        if hov:
            DrawUtils.target_brackets(
                surface, draw_rect.inflate(6, 6), self.highlight,
                arm=10, thickness=2,
            )


@dataclass
class ColumnView:
    """A sector column with its cards and scroll state."""

    sector: WorldSector
    rect: pygame.Rect
    viewport: pygame.Rect
    cards: list[MissionCard]
    base_ys: list[int]
    max_scroll: int
    scroll: int = 0


class MapMenu:
    """The map selection screen (scrollable columns of cards)."""

    MARGIN_X = 48
    COL_GAP = 28
    TOP_Y = 92
    BOTTOM_BAR_H = 74

    def __init__(self, sectors: list[WorldSector]) -> None:
        """Load the fonts and compute the layout.

        Pygame must already be initialised.
        """
        t = MenuTheme
        self.sectors = sectors
        self.notice = ""
        self.scan_y = 0.0
        self.hovered_card: MissionCard | None = None
        self._scale = 1.0
        self._offset = (0.0, 0.0)
        self.header_font = t.load_font(
            42, True, ["impact", "bahnschrift", "arialblack"]
        )
        self.sector_font = t.load_font(
            28, True, ["bahnschrift", "twcen", "arial"]
        )
        self.tag_font = t.load_font(
            15, False, ["consolas", "ubuntumono", "arial"]
        )
        self.code_font = t.load_font(
            15, True, ["consolas", "ubuntumono", "arial"]
        )
        self.card_title_font = t.load_font(
            22, True, ["bahnschrift", "twcen", "arial"]
        )
        self.meta_font = t.load_font(
            14, False, ["consolas", "ubuntumono", "arial"]
        )
        self.hud_font = t.load_font(
            18, True, ["bahnschrift", "consolas", "arial"]
        )
        self.back_button = HudButton(
            rect=pygame.Rect(36, 28, 150, 44),
            label="QUIT",
            accent_color=t.CYAN,
            highlight_color=t.CYAN_LIGHT,
            icon_type="back",
            font=self.hud_font,
            chamfer=10,
        )
        self.dim_overlay = pygame.Surface(
            (t.WIDTH, t.HEIGHT), pygame.SRCALPHA
        )
        self.dim_overlay.fill((6, 15, 26, 175))
        self.status_rect = pygame.Rect(
            self.MARGIN_X, t.HEIGHT - self.BOTTOM_BAR_H - 10,
            t.WIDTH - self.MARGIN_X * 2, 54,
        )
        self.columns = self._build_columns()

    # ---------------------------------------------------------- layout

    def _build_columns(self) -> list[ColumnView]:
        """Create one column (with its cards) per sector."""
        t = MenuTheme
        col_height = t.HEIGHT - self.TOP_Y - self.BOTTOM_BAR_H - 28
        cols = max(1, len(self.sectors))
        col_width = (
            t.WIDTH - self.MARGIN_X * 2 - self.COL_GAP * (cols - 1)
        ) // cols
        card_w = col_width - 40
        columns: list[ColumnView] = []
        for idx, sector in enumerate(self.sectors):
            col_x = self.MARGIN_X + idx * (col_width + self.COL_GAP)
            col_rect = pygame.Rect(col_x, self.TOP_Y, col_width, col_height)
            start_y = self.TOP_Y + 78
            viewport = pygame.Rect(
                col_x + 6, start_y - 4,
                col_width - 12, col_rect.bottom - start_y - 4,
            )
            n = len(sector.missions)
            total_h = n * t.CARD_H + max(0, n - 1) * t.CARD_GAP
            column = ColumnView(
                sector=sector, rect=col_rect, viewport=viewport,
                cards=[], base_ys=[],
                max_scroll=max(0, total_h - viewport.height + 4),
            )
            for m_idx, mission in enumerate(sector.missions):
                base_y = start_y + m_idx * (t.CARD_H + t.CARD_GAP)
                column.cards.append(MissionCard(
                    rect=pygame.Rect(col_x + 14, base_y, card_w, t.CARD_H),
                    mission=mission,
                    accent=sector.accent,
                    highlight=sector.highlight,
                    code_font=self.code_font,
                    title_font=self.card_title_font,
                    meta_font=self.meta_font,
                ))
                column.base_ys.append(base_y)
            columns.append(column)
        return columns

    def _to_logical(
        self, display: pygame.Surface
    ) -> tuple[int, int]:
        """Convert the real mouse position to logical coordinates."""
        t = MenuTheme
        self._scale = min(
            display.get_width() / t.WIDTH,
            display.get_height() / t.HEIGHT,
        )
        self._offset = (
            (display.get_width() - t.WIDTH * self._scale) / 2,
            (display.get_height() - t.HEIGHT * self._scale) / 2,
        )
        mx, my = pygame.mouse.get_pos()
        return (
            int((mx - self._offset[0]) / self._scale),
            int((my - self._offset[1]) / self._scale),
        )

    # ---------------------------------------------------------- logic

    def _handle_events(
        self, mouse_pos: tuple[int, int]
    ) -> tuple[bool, MapMission | None]:
        """Process input. Return (finished, chosen mission)."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return True, None
            if event.type == pygame.VIDEORESIZE:
                continue
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return True, None
            if self.back_button.is_clicked(event):
                return True, None
            if event.type == pygame.MOUSEWHEEL:
                for col in self.columns:
                    if col.rect.collidepoint(mouse_pos):
                        col.scroll = max(0, min(
                            col.max_scroll, col.scroll - event.y * 40
                        ))
            for col in self.columns:
                for card in col.cards:
                    if card.is_clicked(event):
                        return True, card.mission
        return False, None

    def _update(self, mouse_pos: tuple[int, int]) -> None:
        """Update scrolling positions and hover states."""
        self.hovered_card = None
        self.back_button.update(mouse_pos)
        for col in self.columns:
            inside = col.viewport.collidepoint(mouse_pos)
            for card, base_y in zip(col.cards, col.base_ys):
                card.rect.y = base_y - col.scroll
                card.update(mouse_pos if inside else (-1, -1))
                if card.is_hovered:
                    self.hovered_card = card
        hand = self.back_button.is_hovered or self.hovered_card is not None
        pygame.mouse.set_cursor(
            pygame.SYSTEM_CURSOR_HAND if hand
            else pygame.SYSTEM_CURSOR_ARROW
        )
        self.scan_y = (self.scan_y + 1.8) % MenuTheme.HEIGHT

    # ---------------------------------------------------------- drawing

    def _draw_background(
        self, screen: pygame.Surface, background: pygame.Surface | None
    ) -> None:
        """Draw the background, the dark veil and the scan line."""
        t = MenuTheme
        if background is not None:
            screen.blit(background, (0, 0))
        else:
            screen.fill(t.BG_FALLBACK)
        screen.blit(self.dim_overlay, (0, 0))
        scan = pygame.Surface((t.WIDTH, 4), pygame.SRCALPHA)
        pygame.draw.line(scan, (*t.CYAN, 38), (0, 1), (t.WIDTH, 1), 2)
        screen.blit(scan, (0, int(self.scan_y)))
        DrawUtils.glow_text(
            screen, "SELECT SECTOR & MAP", self.header_font,
            t.CYAN_LIGHT, t.CYAN, (t.WIDTH // 2, 48), glow_radius=3,
        )
        self.back_button.draw(screen)

    def _draw_scrollbar(
        self, screen: pygame.Surface, col: ColumnView
    ) -> None:
        """Draw the scrollbar of a column if it can scroll."""
        if col.max_scroll <= 0:
            return
        sector = col.sector
        track = pygame.Rect(
            col.rect.right - 14, col.viewport.top, 5, col.viewport.height
        )
        pygame.draw.rect(screen, sector.accent, track, 1, border_radius=2)
        ratio = col.viewport.height / (col.viewport.height + col.max_scroll)
        thumb_h = max(24, int(track.height * ratio))
        thumb_y = track.top + int(
            (track.height - thumb_h) * col.scroll / col.max_scroll
        )
        pygame.draw.rect(
            screen, sector.highlight,
            pygame.Rect(track.x, thumb_y, track.width, thumb_h),
            border_radius=2,
        )

    def _draw_column(self, screen: pygame.Surface, col: ColumnView) -> None:
        """Draw one column: frame, titles, clipped cards, scrollbar."""
        t = MenuTheme
        sector = col.sector
        layer = pygame.Surface((t.WIDTH, t.HEIGHT), pygame.SRCALPHA)
        r, g, b = sector.accent
        pygame.draw.rect(
            layer, (r // 6, g // 6, b // 6, 115), col.rect, border_radius=8
        )
        pygame.draw.rect(
            layer, (*sector.accent, 130), col.rect, 1, border_radius=8
        )
        screen.blit(layer, (0, 0))
        head_w = col.rect.width - 32
        name = Utils.fit(self.sector_font, sector.name, head_w)
        tag = Utils.fit(self.tag_font, sector.tag, head_w)
        screen.blit(
            self.sector_font.render(name, True, sector.highlight),
            (col.rect.x + 16, col.rect.y + 14),
        )
        screen.blit(
            self.tag_font.render(tag, True, t.MUTED),
            (col.rect.x + 16, col.rect.y + 46),
        )
        pygame.draw.line(
            screen, sector.accent,
            (col.rect.x + 14, col.rect.y + 68),
            (col.rect.right - 14, col.rect.y + 68), 1,
        )
        screen.set_clip(col.viewport)
        for card in col.cards:
            card.draw(screen)
        screen.set_clip(None)
        self._draw_scrollbar(screen, col)

    def _draw_status_bar(self, screen: pygame.Surface) -> None:
        """Draw the bottom bar: hovered map info, error or help."""
        t = MenuTheme
        pygame.draw.rect(screen, (10, 24, 38), self.status_rect,
                         border_radius=6)
        pygame.draw.rect(screen, t.CYAN, self.status_rect, 1,
                         border_radius=6)
        card = self.hovered_card
        if card is not None:
            text = (
                f"[{card.mission.world}] {card.mission.code} — "
                f"{card.mission.title}  |  PATH: {card.mission.path}"
            )
            color = card.highlight
        elif self.notice:
            text, color = self.notice, t.ERROR
        else:
            text = "CLICK A MAP TO LAUNCH  •  WHEEL: SCROLL  •  ESC: QUIT"
            color = t.WHITE
        text = Utils.fit(self.hud_font, text, self.status_rect.width - 24)
        surf = self.hud_font.render(text, True, color)
        screen.blit(surf, surf.get_rect(center=self.status_rect.center))

    def _present(
        self, screen: pygame.Surface, display: pygame.Surface
    ) -> None:
        """Scale the logical screen onto the real window."""
        t = MenuTheme
        display.fill(t.BG_FALLBACK)
        size = (
            max(1, int(t.WIDTH * self._scale)),
            max(1, int(t.HEIGHT * self._scale)),
        )
        scaled = pygame.transform.smoothscale(screen, size)
        display.blit(
            scaled, (int(self._offset[0]), int(self._offset[1]))
        )
        pygame.display.flip()

    def run(
        self,
        screen: pygame.Surface,
        clock: pygame.time.Clock,
        background: pygame.Surface | None,
        notice: str = "",
    ) -> MapMission | None:
        """Show the menu until the user picks a map or quits.

        Args:
            screen: Logical surface the menu is drawn on.
            clock: Clock used to limit the frame rate.
            background: Optional background image.
            notice: Error message to show in the status bar.

        Returns:
            The chosen mission, or None if the user quits.
        """
        self.notice = notice
        while True:
            display = pygame.display.get_surface()
            if display is None:
                return None
            mouse_pos = self._to_logical(display)
            done, mission = self._handle_events(mouse_pos)
            if done:
                return mission
            self._update(mouse_pos)
            self._draw_background(screen, background)
            for col in self.columns:
                self._draw_column(screen, col)
            self._draw_status_bar(screen)
            self._present(screen, display)
            clock.tick(MenuTheme.FPS)


class App:
    """Application: menu -> simulation -> menu."""

    DEFAULT_MAPS_DIR = Path("maps")

    def __init__(self, folder: Path, terminal_output: bool = False) -> None:
        """Store the maps folder and the output option."""
        self.folder = folder
        self.terminal_output = terminal_output
        self.runner = SimulationRunner()

    @staticmethod
    def _init_window() -> tuple[pygame.Surface, pygame.time.Clock]:
        """Create the window and the logical screen."""
        t = MenuTheme
        pygame.init()
        if t.ICON_IMAGE.exists():
            pygame.display.set_icon(pygame.image.load(str(t.ICON_IMAGE)))
        pygame.display.set_mode((t.WIDTH, t.HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption("FLY IN")
        return pygame.Surface((t.WIDTH, t.HEIGHT)), pygame.time.Clock()

    def run(self) -> None:
        """Run the application until the user quits."""
        sectors = MapCatalog.build(self.folder)
        if not sectors:
            print(f"Error: no .txt map found in {self.folder}",
                  file=sys.stderr)
            sys.exit(1)
        screen, clock = self._init_window()
        background = MenuTheme.load_background(
            MenuTheme.WIDTH, MenuTheme.HEIGHT
        )
        menu = MapMenu(sectors)
        notice = ""
        while True:
            mission = menu.run(screen, clock, background, notice)
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
            if mission is None:
                break
            try:
                graph, planner, paths = self.runner.run(str(mission.path))
            except (ParsingError, FileError, UnsolvableMapError) as e:
                notice = f"ERROR: {e}"
                print(notice, file=sys.stderr)
                continue
            notice = ""
            if self.terminal_output:
                Utils.print_in_color(graph, planner, paths)
            try:
                Visualizer(
                    graph, paths,
                    title=f"{mission.world} - {mission.title}",
                    back_label="MENU",
                ).run(quit_on_exit=False)
            except DisplayError as e:
                print(f"Warning: {e}", file=sys.stderr)
        pygame.quit()


def main() -> None:
    """Parse the command line and run the application."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "maps_dir", nargs="?", type=Path, default=App.DEFAULT_MAPS_DIR,
        help="Folder containing the maps",
    )
    parser.add_argument(
        "--terminal", action="store_true",
        help="Print each simulation result in the terminal",
    )
    args = parser.parse_args()
    App(args.maps_dir, terminal_output=args.terminal).run()


if __name__ == "__main__":
    main()
