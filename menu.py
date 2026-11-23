from dataclasses import dataclass
from pathlib import Path
import sys
import pygame

from error import DisplayError, FileError, ParsingError, UnsolvableMapError
from runner import SimulationRunner
from visualizer import Visualizer  # Adapte ce nom de module si nécessaire


# --- CONFIGURATION ---
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
FPS = 60
DEFAULT_MAPS_DIR = Path("maps")
BG_IMAGE_PATH = Path("background.jpg")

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
    """Représente une carte jouable dans un secteur."""

    world: str
    code: str
    title: str
    path: Path
    summary: str = "READY FOR DEPLOYMENT"


@dataclass(frozen=True)
class WorldSector:
    """Représente un monde / niveau de difficulté contenant des maps."""

    name: str
    tag: str
    accent: tuple[int, int, int]
    highlight: tuple[int, int, int]
    missions: list[MapMission]


def load_font(
    size: int,
    bold: bool = False,
    candidates: list[str] | None = None,
) -> pygame.font.Font:
    """Charge une police disponible sur le système, sinon la police par défaut."""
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
    """Charge et redimensionne l'image de fond si présente."""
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
    """Dessine un texte avec un halo lumineux (effet néon)."""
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


def get_chamfered_points(rect: pygame.Rect, chamfer: int = 16) -> list[tuple[int, int]]:
    """Retourne les sommets d'un rectangle aux coins coupés (style HUD sci-fi)."""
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


def draw_target_brackets(
    surface: pygame.Surface,
    rect: pygame.Rect,
    color: tuple[int, int, int],
    arm: int = 12,
    thickness: int = 2,
) -> None:
    """Dessine des coins de visée autour d'un rectangle sélectionné/survolé."""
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


class HudButton:
    """Bouton interactif au style HUD futuriste."""

    def __init__(
        self,
        rect: pygame.Rect,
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

    def draw(self, surface: pygame.Surface) -> None:
        draw_rect = self.rect.inflate(8, 6) if self.is_hovered else self.rect
        points = get_chamfered_points(draw_rect, chamfer=self.chamfer)

        btn_layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)

        glow_alpha = 90 if self.is_hovered else 45
        for offset in (8, 4):
            outer_pts = get_chamfered_points(
                draw_rect.inflate(offset * 2, offset * 2), self.chamfer + 2
            )
            pygame.draw.polygon(
                btn_layer, (*self.accent_color, glow_alpha // 2), outer_pts, width=3
            )

        bg_alpha = 155 if self.is_hovered else 100
        r, g, b = self.accent_color
        pygame.draw.polygon(btn_layer, (r // 4, g // 4, b // 4, bg_alpha), points)

        border_color = self.highlight_color if self.is_hovered else self.accent_color
        pygame.draw.polygon(btn_layer, (*border_color, 240), points, width=3)

        inner_pts = get_chamfered_points(
            draw_rect.inflate(-10, -10), chamfer=max(6, self.chamfer - 4)
        )
        pygame.draw.polygon(btn_layer, (*self.accent_color, 130), inner_pts, width=1)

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
                pygame.draw.polygon(surface, COLOR_WHITE, tri)
            elif self.icon_type == "power":
                pygame.draw.circle(surface, COLOR_WHITE, (icon_x, icon_y + 1), 10, width=2)
                pygame.draw.line(
                    surface, COLOR_WHITE, (icon_x, icon_y - 12), (icon_x, icon_y - 1), width=3
                )
            elif self.icon_type == "back":
                arr = [
                    (icon_x + 6, icon_y - 8),
                    (icon_x - 6, icon_y),
                    (icon_x + 6, icon_y + 8),
                ]
                pygame.draw.lines(surface, COLOR_WHITE, False, arr, width=3)

        text_surf = self.font.render(self.label, True, COLOR_WHITE)
        text_rect = text_surf.get_rect(
            center=(draw_rect.centerx + icon_offset, draw_rect.centery)
        )
        surface.blit(text_surf, text_rect)


class MissionCard:
    """Carte de sélection d'une map dans un secteur."""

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
        self.rect = rect
        self.mission = mission
        self.accent = accent
        self.highlight = highlight
        self.code_font = code_font
        self.title_font = title_font
        self.meta_font = meta_font
        self.is_hovered = False

    def update(self, mouse_pos: tuple[int, int]) -> None:
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def is_clicked(self, event: pygame.event.Event) -> bool:
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.is_hovered
        )

    def draw(self, surface: pygame.Surface) -> None:
        draw_rect = self.rect.inflate(6, 4) if self.is_hovered else self.rect
        points = get_chamfered_points(draw_rect, chamfer=12)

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
        code_surf = self.code_font.render(self.mission.code, True, border_color)
        surface.blit(code_surf, (text_x, draw_rect.y + 12))

        title_surf = self.title_font.render(self.mission.title, True, COLOR_WHITE)
        surface.blit(title_surf, (text_x, draw_rect.y + 34))

        exists_tag = "FILE OK" if self.mission.path.exists() else "NO FILE"
        meta_text = f"{self.mission.summary}  •  {exists_tag}"
        meta_surf = self.meta_font.render(meta_text, True, COLOR_MUTED)
        surface.blit(meta_surf, (text_x, draw_rect.y + 62))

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
    """Affiche les secteurs (EASY, MEDIUM, HARD, etc.) et leurs maps."""
    header_font = load_font(
        42, bold=True, candidates=["impact", "bahnschrift", "arialblack"]
    )
    sector_font = load_font(28, bold=True, candidates=["bahnschrift", "twcen", "arial"])
    tag_font = load_font(15, bold=False, candidates=["consolas", "ubuntumono", "arial"])
    code_font = load_font(15, bold=True, candidates=["consolas", "ubuntumono", "arial"])
    card_title_font = load_font(
        22, bold=True, candidates=["bahnschrift", "twcen", "arial"]
    )
    meta_font = load_font(14, bold=False, candidates=["consolas", "ubuntumono", "arial"])
    hud_font = load_font(18, bold=True, candidates=["bahnschrift", "consolas", "arial"])

    back_button = HudButton(
        rect=pygame.Rect(36, 28, 150, 44),
        label="QUIT",
        accent_color=COLOR_CYAN,
        highlight_color=COLOR_CYAN_LIGHT,
        icon_type="back",
        font=hud_font,
        chamfer=10,
    )

    # Disposition des colonnes de secteurs
    margin_x = 48
    col_gap = 28
    top_y = 92
    bottom_bar_h = 74
    col_height = WINDOW_HEIGHT - top_y - bottom_bar_h - 28
    cols = max(1, len(sectors))
    col_width = (WINDOW_WIDTH - margin_x * 2 - col_gap * (cols - 1)) // cols
    cards: list[MissionCard] = []
    col_rects: list[tuple[WorldSector, pygame.Rect]] = []

    for col_idx, sector in enumerate(sectors):
        col_x = margin_x + col_idx * (col_width + col_gap)
        col_rect = pygame.Rect(col_x, top_y, col_width, col_height)
        col_rects.append((sector, col_rect))

        card_gap = 14
        cards_start_y = top_y + 78
        available_h = col_rect.bottom - cards_start_y - 14
        n = max(1, len(sector.missions))
        card_h = min(96, max(44, (available_h - card_gap * (n - 1)) // n))
        card_w = col_width - 28

        for m_idx, mission in enumerate(sector.missions):
            card_y = cards_start_y + m_idx * (card_h + card_gap)
            card_rect = pygame.Rect(col_x + 14, card_y, card_w, card_h)
            cards.append(
                MissionCard(
                    rect=card_rect,
                    mission=mission,
                    accent=sector.accent,
                    highlight=sector.highlight,
                    code_font=code_font,
                    title_font=card_title_font,
                    meta_font=meta_font,
                )
            )

    # Voile sombre semi-transparent pour garder le texte très lisible sur la carte
    dim_overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    dim_overlay.fill((6, 15, 26, 175))

    scan_y = 0.0

    while True:
        mouse_pos = pygame.mouse.get_pos()
        hovered_card: MissionCard | None = None

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                return None
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                return None
            if back_button.is_clicked(event):
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                return None
            for card in cards:
                if card.is_clicked(event):
                    pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                    return card.mission

        back_button.update(mouse_pos)
        for card in cards:
            card.update(mouse_pos)
            if card.is_hovered:
                hovered_card = card

        pygame.mouse.set_cursor(
            pygame.SYSTEM_CURSOR_HAND
            if (back_button.is_hovered or hovered_card is not None)
            else pygame.SYSTEM_CURSOR_ARROW
        )

        scan_y = (scan_y + 1.8) % WINDOW_HEIGHT

        # Rendu du fond + voile tactique
        if background is not None:
            screen.blit(background, (0, 0))
        else:
            screen.fill(COLOR_BG_FALLBACK)
        screen.blit(dim_overlay, (0, 0))

        # Ligne de balayage HUD discrète
        scan_layer = pygame.Surface((WINDOW_WIDTH, 4), pygame.SRCALPHA)
        pygame.draw.line(scan_layer, (*COLOR_CYAN, 38), (0, 1), (WINDOW_WIDTH, 1), 2)
        screen.blit(scan_layer, (0, int(scan_y)))

        # Titre de l'écran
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

        # Colonnes des secteurs
        for sector, col_rect in col_rects:
            col_layer = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            r, g, b = sector.accent
            pygame.draw.rect(
                col_layer, (r // 6, g // 6, b // 6, 115), col_rect, border_radius=8
            )
            pygame.draw.rect(
                col_layer, (*sector.accent, 130), col_rect, width=1, border_radius=8
            )
            screen.blit(col_layer, (0, 0))

            sec_surf = sector_font.render(sector.name, True, sector.highlight)
            screen.blit(sec_surf, (col_rect.x + 16, col_rect.y + 14))

            tag_surf = tag_font.render(sector.tag, True, COLOR_MUTED)
            screen.blit(tag_surf, (col_rect.x + 16, col_rect.y + 46))

            pygame.draw.line(
                screen,
                sector.accent,
                (col_rect.x + 14, col_rect.y + 68),
                (col_rect.right - 14, col_rect.y + 68),
                1,
            )

        # Cartes de maps
        for card in cards:
            card.draw(screen)

        # Bandeau de télémétrie en bas
        status_rect = pygame.Rect(
            margin_x,
            WINDOW_HEIGHT - bottom_bar_h - 10,
            WINDOW_WIDTH - margin_x * 2,
            54,
        )
        pygame.draw.rect(screen, (10, 24, 38), status_rect, border_radius=6)
        pygame.draw.rect(screen, COLOR_CYAN, status_rect, width=1, border_radius=6)

        if hovered_card is not None:
            info_str = (
                f"[{hovered_card.mission.world}] {hovered_card.mission.code} — "
                f"{hovered_card.mission.title}  |  PATH: {hovered_card.mission.path}"
            )
            info_color = hovered_card.highlight
        elif notice:
            info_str = notice[:120]
            info_color = (255, 110, 110)
        else:
            info_str = "CLICK A MAP TO LAUNCH THE SIMULATION  •  ESC: QUIT"
            info_color = COLOR_WHITE

        info_surf = hud_font.render(info_str, True, info_color)
        screen.blit(info_surf, info_surf.get_rect(center=status_rect.center))

        pygame.display.flip()
        clock.tick(FPS)


def _missions(world: str, files: list[Path]) -> list[MapMission]:
    """Construit la liste des missions d'une catégorie."""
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
    """Scanne un dossier : un secteur par sous-dossier, fichiers .txt isolés dans OTHERS."""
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


def run_app(folder: Path) -> None:
    """Affiche le menu de sélection, lance la simulation choisie, puis revient au menu."""
    sectors = build_sectors(folder)
    if not sectors:
        print(f"Error: no .txt map found in {folder}", file=sys.stderr)
        sys.exit(1)

    runner = SimulationRunner()
    notice = ""

    while True:
        pygame.init()
        screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("FLY IN")
        clock = pygame.time.Clock()
        background = load_background(WINDOW_WIDTH, WINDOW_HEIGHT)

        mission = run_sector_select(screen, clock, background, sectors, notice)
        if mission is None:
            break

        try:
            graph, planner, paths = runner.run(str(mission.path))
        except (ParsingError, FileError, UnsolvableMapError) as e:
            notice = f"ERROR: {e}"
            print(notice, file=sys.stderr)
            continue

        notice = ""
        #for line in planner.to_lines(paths):
        #    print(line)

        pygame.quit()
        try:
            Visualizer(graph, paths).run()
        except DisplayError as e:
            print(f"Warning: {e}", file=sys.stderr)

    pygame.quit()


def main() -> None:
    maps_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_MAPS_DIR
    run_app(maps_dir)


if __name__ == "__main__":
    main()
