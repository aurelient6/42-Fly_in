from dataclasses import dataclass
from pathlib import Path
import argparse
from utils import Utils
import sys
import pygame

from error import DisplayError, FileError, ParsingError, UnsolvableMapError
from hud_button import HudButton
from runner import SimulationRunner
from visualizer import Visualizer


# --- CONFIGURATION ---
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
FPS = 60
CARD_H = 88
CARD_GAP = 14
DEFAULT_MAPS_DIR = Path("maps")
BG_IMAGE_PATH = Path(__file__).parent / "background.jpg"

# Palette de couleurs (tirée du thème HUD)
COLOR_BG_FALLBACK = (8, 20, 33)
COLOR_CYAN = (34, 211, 238)
COLOR_CYAN_LIGHT = (186, 243, 255)
COLOR_ORANGE = (245, 130, 32)
COLOR_ORANGE_LIGHT = (255, 214, 179)
COLOR_MAGENTA = (192, 132, 252)
COLOR_MAGENTA_LIGHT = (243, 212, 255)
COLOR_WHITE = (235, 248, 255)
COLOR_MUTED = (148, 175, 202)

PALETTE: list[tuple[tuple[int, int, int], tuple[int, int, int]]] = [
    (COLOR_CYAN, COLOR_CYAN_LIGHT),
    (COLOR_ORANGE, COLOR_ORANGE_LIGHT),
    (COLOR_MAGENTA, COLOR_MAGENTA_LIGHT),
]
ORDER: dict[str, int] = {"easy": 0, "medium": 1, "hard": 2}


@dataclass(frozen=True)
class MapMission:
    """Represent a playable map in a sector."""

    world: str
    code: str
    title: str
    path: Path
    summary: str = "READY FOR DEPLOYMENT"


@dataclass(frozen=True)
class WorldSector:
    """Represent a world or difficulty level containing maps."""

    name: str
    tag: str
    accent: tuple[int, int, int]
    highlight: tuple[int, int, int]
    missions: list[MapMission]


@dataclass
class ColumnView:
    """Represent a sector column containing cards and scroll state."""

    sector: WorldSector
    rect: pygame.Rect
    viewport: pygame.Rect
    cards: list["MissionCard"]
    base_ys: list[int]
    max_scroll: int
    scroll: int = 0


def load_font(
    size: int,
    bold: bool = False,
    candidates: list[str] | None = None,
) -> pygame.font.Font:
    """Load an available system font or the default Pygame font.

    Args:
        size: Font size in pixels.
        bold: Whether to load a bold font.
        candidates: Font names to try, in priority order.

    Returns:
        The matched Pygame font or a system font fallback.
    """
    preferred_fonts = candidates or [
        "bahnschrift",
        "agencyfb",
        "ocraextended",
        "consolas",
        "ubuntumono",
        "twcen",
        "arial",
    ]
    for name in preferred_fonts:
        matched = pygame.font.match_font(name, bold=bold)
        if matched:
            return pygame.font.Font(matched, size)
    return pygame.font.SysFont(None, size, bold=bold)


def load_background(width: int, height: int) -> pygame.Surface | None:
    """Load and resize the background image when available.

    Args:
        width: Requested background width.
        height: Requested background height.

    Returns:
        The resized image surface, or ``None`` when no image is present.
    """
    if BG_IMAGE_PATH.exists():
        raw_bg = pygame.image.load(str(BG_IMAGE_PATH)).convert()
        return pygame.transform.smoothscale(raw_bg, (width, height))
    return None


def draw_glow_text(
    surface: pygame.Surface,
    text: str,
    font: pygame.font.Font,
    main_color: tuple[int, int, int],
    glow_color: tuple[int, int, int],
    center: tuple[int, int],
    glow_radius: int = 4,
) -> pygame.Rect:
    """Draw text with a glowing neon halo.

    Args:
        surface: Surface on which to render the text.
        text: Text to draw.
        font: Pygame font used for rendering.
        main_color: Main text color.
        glow_color: Halo color.
        center: Center position of the text.
        glow_radius: Maximum distance between the text and halo.

    Returns:
        The rectangle enclosing the main text.
    """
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


def draw_target_brackets(
    surface: pygame.Surface,
    rect: pygame.Rect,
    color: tuple[int, int, int],
    arm: int = 12,
    thickness: int = 2,
) -> None:
    """Draw targeting brackets around a selected or hovered rectangle.

    Args:
        surface: Surface on which to draw.
        rect: Rectangle to frame.
        color: Bracket color.
        arm: Length of each bracket arm.
        thickness: Line thickness.
    """
    x, y, w, h = rect.x, rect.y, rect.width, rect.height
    # Haut-gauche
    pygame.draw.line(surface, color, (x, y), (x + arm, y), thickness)
    pygame.draw.line(surface, color, (x, y), (x, y + arm), thickness)
    # Haut-droit
    pygame.draw.line(surface, color, (x + w, y), (x + w - arm, y), thickness)
    pygame.draw.line(surface, color, (x + w, y), (x + w, y + arm), thickness)
    # Bas-gauche
    pygame.draw.line(surface, color, (x, y + h), (x + arm, y + h), thickness)
    pygame.draw.line(surface, color, (x, y + h), (x, y + h - arm), thickness)
    # Bas-droit
    pygame.draw.line(surface, color, (x + w, y + h), (x + w - arm, y + h), thickness)
    pygame.draw.line(surface, color, (x + w, y + h), (x + w, y + h - arm), thickness)


class MissionCard:
    """Represent a selectable map card in a sector."""

    def __init__(
        self,
        rect: pygame.Rect,
        mission: MapMission,
        accent: tuple[int, int, int],
        highlight: tuple[int, int, int],
        code_font: pygame.font.Font,
        title_font: pygame.font.Font,
        meta_font: pygame.font.Font,
    ) -> None:
        """Initialize the card and store its rendering resources."""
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
        """Return whether this card received a left mouse click."""
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.is_hovered
        )

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the card and its mission details on a Pygame surface."""
        draw_rect = self.rect.inflate(6, 4) if self.is_hovered else self.rect
        points = HudButton.get_chamfered_points(draw_rect, chamfer=12)

        layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        r, g, b = self.accent
        bg_alpha = 165 if self.is_hovered else 105
        pygame.draw.polygon(layer, (r // 5, g // 5, b // 5, bg_alpha), points)

        border_color = self.highlight if self.is_hovered else self.accent
        pygame.draw.polygon(
            layer, (*border_color, 235 if self.is_hovered else 170), points, width=2
        )

        # Barre latérale colorée à gauche de la carte
        bar_rect = pygame.Rect(
            draw_rect.x + 8, draw_rect.y + 12, 4, max(4, draw_rect.height - 24)
        )
        pygame.draw.rect(layer, (*border_color, 240), bar_rect, border_radius=2)

        surface.blit(layer, (0, 0))

        text_x = draw_rect.x + 24
        max_w = draw_rect.width - 24 - 14
        code = Utils.fit(self.code_font, self.mission.code, max_w)
        title = Utils.fit(self.title_font, self.mission.title, max_w)
        exists_tag = "FILE OK" if self.exists else "NO FILE"
        meta = Utils.fit(
            self.meta_font, f"{self.mission.summary}  •  {exists_tag}", max_w
        )
        surface.blit(
            self.code_font.render(code, True, border_color),
            (text_x, draw_rect.y + 12),
        )
        surface.blit(
            self.title_font.render(title, True, COLOR_WHITE),
            (text_x, draw_rect.y + 34),
        )
        surface.blit(
            self.meta_font.render(meta, True, COLOR_MUTED),
            (text_x, draw_rect.y + 62),
        )

        if self.is_hovered:
            draw_target_brackets(
                surface, draw_rect.inflate(6, 6), self.highlight, arm=10, thickness=2
            )


def run_sector_select(
    screen: pygame.Surface,
    clock: pygame.time.Clock,
    background: pygame.Surface | None,
    sectors: list[WorldSector],
    notice: str = "",
) -> MapMission | None:
    """Display the sectors and scrollable maps, then return the selection.

    Args:
        screen: Main Pygame rendering surface.
        clock: Pygame clock used to limit the frame rate.
        background: Optional background surface.
        sectors: Sectors to display in the menu.
        notice: Optional error or status message.

    Returns:
        The selected mission, or ``None`` when the user exits.
    """
    header_font = load_font(
        42, bold=True, candidates=["impact", "bahnschrift", "arialblack"]
    )
    sector_font = load_font(
        28, bold=True, candidates=["bahnschrift", "twcen", "arial"]
    )
    tag_font = load_font(
        15, bold=False, candidates=["consolas", "ubuntumono", "arial"]
    )
    code_font = load_font(
        15, bold=True, candidates=["consolas", "ubuntumono", "arial"]
    )
    card_title_font = load_font(
        22, bold=True, candidates=["bahnschrift", "twcen", "arial"]
    )
    meta_font = load_font(
        14, bold=False, candidates=["consolas", "ubuntumono", "arial"]
    )
    hud_font = load_font(
        18, bold=True, candidates=["bahnschrift", "consolas", "arial"]
    )

    back_button = HudButton(
        rect=pygame.Rect(36, 28, 150, 44),
        label="QUIT",
        accent_color=COLOR_CYAN,
        highlight_color=COLOR_CYAN_LIGHT,
        icon_type="back",
        font=hud_font,
        chamfer=10,
    )

    margin_x = 48
    col_gap = 28
    top_y = 92
    bottom_bar_h = 74
    col_height = WINDOW_HEIGHT - top_y - bottom_bar_h - 28
    cols = max(1, len(sectors))
    col_width = (WINDOW_WIDTH - margin_x * 2 - col_gap * (cols - 1)) // cols
    card_w = col_width - 40  # room left for the scrollbar

    columns: list[ColumnView] = []
    for col_idx, sector in enumerate(sectors):
        col_x = margin_x + col_idx * (col_width + col_gap)
        col_rect = pygame.Rect(col_x, top_y, col_width, col_height)
        start_y = top_y + 78
        viewport = pygame.Rect(
            col_x + 6, start_y - 4,
            col_width - 12, col_rect.bottom - start_y - 4,
        )
        n = len(sector.missions)
        total_h = n * CARD_H + max(0, n - 1) * CARD_GAP
        column = ColumnView(
            sector=sector, rect=col_rect, viewport=viewport,
            cards=[], base_ys=[],
            max_scroll=max(0, total_h - viewport.height + 4),
        )
        for m_idx, mission in enumerate(sector.missions):
            base_y = start_y + m_idx * (CARD_H + CARD_GAP)
            column.cards.append(MissionCard(
                rect=pygame.Rect(col_x + 14, base_y, card_w, CARD_H),
                mission=mission,
                accent=sector.accent,
                highlight=sector.highlight,
                code_font=code_font,
                title_font=card_title_font,
                meta_font=meta_font,
            ))
            column.base_ys.append(base_y)
        columns.append(column)

    dim_overlay = pygame.Surface(
        (WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA
    )
    dim_overlay.fill((6, 15, 26, 175))
    scan_y = 0.0

    while True:
        display = pygame.display.get_surface()
        scale = min(
            display.get_width() / WINDOW_WIDTH,
            display.get_height() / WINDOW_HEIGHT,
        )
        offset_x = (display.get_width() - WINDOW_WIDTH * scale) / 2
        offset_y = (display.get_height() - WINDOW_HEIGHT * scale) / 2
        physical_mouse_pos = pygame.mouse.get_pos()
        mouse_pos = (
            int((physical_mouse_pos[0] - offset_x) / scale),
            int((physical_mouse_pos[1] - offset_y) / scale),
        )
        hovered_card: MissionCard | None = None

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.VIDEORESIZE:
                continue
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return None
            if back_button.is_clicked(event):
                return None
            if event.type == pygame.MOUSEWHEEL:
                for col in columns:
                    if col.rect.collidepoint(mouse_pos):
                        col.scroll = max(
                            0, min(col.max_scroll, col.scroll - event.y * 40)
                        )
            for col in columns:
                for card in col.cards:
                    if card.is_clicked(event):
                        return card.mission

        back_button.update(mouse_pos)
        for col in columns:
            inside = col.viewport.collidepoint(mouse_pos)
            for card, base_y in zip(col.cards, col.base_ys):
                card.rect.y = base_y - col.scroll
                card.update(mouse_pos if inside else (-1, -1))
                if card.is_hovered:
                    hovered_card = card

        pygame.mouse.set_cursor(
            pygame.SYSTEM_CURSOR_HAND
            if (back_button.is_hovered or hovered_card is not None)
            else pygame.SYSTEM_CURSOR_ARROW
        )

        scan_y = (scan_y + 1.8) % WINDOW_HEIGHT
        if background is not None:
            screen.blit(background, (0, 0))
        else:
            screen.fill(COLOR_BG_FALLBACK)
        screen.blit(dim_overlay, (0, 0))

        scan_layer = pygame.Surface((WINDOW_WIDTH, 4), pygame.SRCALPHA)
        pygame.draw.line(
            scan_layer, (*COLOR_CYAN, 38), (0, 1), (WINDOW_WIDTH, 1), 2
        )
        screen.blit(scan_layer, (0, int(scan_y)))

        draw_glow_text(
            surface=screen,
            text="SELECT SECTOR & MAP",
            font=header_font,
            main_color=COLOR_CYAN_LIGHT,
            glow_color=COLOR_CYAN,
            center=(WINDOW_WIDTH // 2, 48),
            glow_radius=3,
        )
        back_button.draw(screen)

        for col in columns:
            sector = col.sector
            col_layer = pygame.Surface(
                (WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA
            )
            r, g, b = sector.accent
            pygame.draw.rect(
                col_layer, (r // 6, g // 6, b // 6, 115), col.rect,
                border_radius=8,
            )
            pygame.draw.rect(
                col_layer, (*sector.accent, 130), col.rect, width=1,
                border_radius=8,
            )
            screen.blit(col_layer, (0, 0))

            head_w = col.rect.width - 32
            name = Utils.fit(sector_font, sector.name, head_w)
            tag = Utils.fit(tag_font, sector.tag, head_w)
            screen.blit(
                sector_font.render(name, True, sector.highlight),
                (col.rect.x + 16, col.rect.y + 14),
            )
            screen.blit(
                tag_font.render(tag, True, COLOR_MUTED),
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

            if col.max_scroll > 0:
                track = pygame.Rect(
                    col.rect.right - 14, col.viewport.top,
                    5, col.viewport.height,
                )
                pygame.draw.rect(
                    screen, (*sector.accent,), track, width=1,
                    border_radius=2,
                )
                ratio = col.viewport.height / (
                    col.viewport.height + col.max_scroll
                )
                thumb_h = max(24, int(track.height * ratio))
                thumb_y = track.top + int(
                    (track.height - thumb_h) * col.scroll / col.max_scroll
                )
                pygame.draw.rect(
                    screen, sector.highlight,
                    pygame.Rect(track.x, thumb_y, track.width, thumb_h),
                    border_radius=2,
                )

        status_rect = pygame.Rect(
            margin_x, WINDOW_HEIGHT - bottom_bar_h - 10,
            WINDOW_WIDTH - margin_x * 2, 54,
        )
        pygame.draw.rect(screen, (10, 24, 38), status_rect, border_radius=6)
        pygame.draw.rect(
            screen, COLOR_CYAN, status_rect, width=1, border_radius=6
        )

        if hovered_card is not None:
            info_str = (
                f"[{hovered_card.mission.world}] "
                f"{hovered_card.mission.code} — "
                f"{hovered_card.mission.title}  |  "
                f"PATH: {hovered_card.mission.path}"
            )
            info_color = hovered_card.highlight
        elif notice:
            info_str = notice
            info_color = (255, 110, 110)
        else:
            info_str = (
                "CLICK A MAP TO LAUNCH  •  WHEEL: SCROLL  •  ESC: QUIT"
            )
            info_color = COLOR_WHITE
        info_str = Utils.fit(hud_font, info_str, status_rect.width - 24)
        info_surf = hud_font.render(info_str, True, info_color)
        screen.blit(info_surf, info_surf.get_rect(center=status_rect.center))

        display.fill(COLOR_BG_FALLBACK)
        scaled_size = (
            max(1, int(WINDOW_WIDTH * scale)),
            max(1, int(WINDOW_HEIGHT * scale)),
        )
        scaled_screen = pygame.transform.smoothscale(screen, scaled_size)
        display.blit(scaled_screen, (int(offset_x), int(offset_y)))
        pygame.display.flip()
        clock.tick(FPS)


def _missions(world: str, files: list[Path]) -> list[MapMission]:
    """Build the mission list for a category.

    Args:
        world: World or difficulty name.
        files: Map files belonging to the category.

    Returns:
        Missions generated in sorted file order.
    """
    return [
        MapMission(
            world=world,
            code=f"MAP {i + 1:02d}",
            title=f.stem.upper().replace("_", " "),
            path=f,
        )
        for i, f in enumerate(sorted(files))
    ]


def build_sectors(folder: Path) -> list[WorldSector]:
    """Scan a folder and create one sector per subfolder.

    ``.txt`` files placed directly in the folder are grouped under ``OTHERS``.

    Args:
        folder: Root directory containing map folders and files.

    Returns:
        The constructed sectors, or an empty list for an invalid directory.
    """
    if not folder.exists() or not folder.is_dir():
        return []

    groups: list[tuple[str, list[Path]]] = []
    subdirs = sorted(
        (d for d in folder.iterdir() if d.is_dir()),
        key=lambda d: (ORDER.get(d.name.lower(), 99), d.name.lower()),
    )
    for d in subdirs:
        files = list(d.glob("*.txt"))
        if files:
            groups.append((d.name.upper(), files))

    loose = list(folder.glob("*.txt"))
    if loose:
        groups.append(("OTHERS", loose))

    sectors: list[WorldSector] = []
    for i, (name, files) in enumerate(groups):
        accent, highlight = PALETTE[i % len(PALETTE)]
        sectors.append(
            WorldSector(
                name=name,
                tag=f"SECTOR {i + 1:02d}",
                accent=accent,
                highlight=highlight,
                missions=_missions(name, files),
            )
        )
    return sectors


def run_app(folder: Path, terminal_output: bool = False) -> None:
    """Display the menu, run selected simulations, and return to the menu.

    Args:
        folder: Root directory containing available maps.
        terminal_output: Whether to print each simulation result to the terminal.
    """
    sectors = build_sectors(folder)
    if not sectors:
        print(f"Error: no .txt map found in {folder}", file=sys.stderr)
        sys.exit(1)

    runner = SimulationRunner()
    notice = ""

    pygame.init()
    icone = pygame.image.load("icone.jpg")
    pygame.display.set_icon(icone)
    pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE)
    screen = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("FLY IN")
    clock = pygame.time.Clock()
    background = load_background(WINDOW_WIDTH, WINDOW_HEIGHT)

    while True:
        mission = run_sector_select(screen, clock, background, sectors, notice)
        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
        if mission is None:
            break

        try:
            graph, planner, paths = runner.run(str(mission.path))
        except (ParsingError, FileError, UnsolvableMapError) as e:
            notice = f"ERROR: {e}"
            print(notice, file=sys.stderr)
            continue

        notice = ""
        if terminal_output:
            Utils.print_in_color(graph, planner, paths)

        try:
            Visualizer(
                graph,
                paths,
                title=f"{mission.world} - {mission.title}",
                back_label="MENU",
            ).run(quit_on_exit=False)
        except DisplayError as e:
            print(f"Warning: {e}", file=sys.stderr)

    pygame.quit()


def main() -> None:
    """Parse command-line arguments and run the application."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "maps_dir",
        nargs="?",
        type=Path,
        default=DEFAULT_MAPS_DIR,
        help="Dossier contenant les cartes",
    )
    parser.add_argument(
        "--terminal",
        action="store_true",
        help="Affiche le résultat de chaque simulation dans le terminal",
    )
    args = parser.parse_args()
    run_app(args.maps_dir, terminal_output=args.terminal)


if __name__ == "__main__":
    main()
