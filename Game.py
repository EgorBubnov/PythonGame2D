"""
"Это МЫ" — 2D пиксельная мини-игра.
Состояния: MENU -> CHAR_SELECT -> LEVEL_1.
Чтобы добавить LEVEL_2/LEVEL_3: создать класс по образцу Level1State
и добавить его в Game.state_classes.
"""

import sys
import os
import pygame

if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

WINDOW_WIDTH, WINDOW_HEIGHT = 800, 600
# 480x270 вместо 320x180 — на маленьком холсте текст получал слишком
# мало пикселей на символ и был нечитаемым при масштабировании на весь экран
VIRTUAL_WIDTH, VIRTUAL_HEIGHT = 480, 270
FPS = 60

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SPRITE_YA = os.path.join(BASE_DIR, "ya.png")
SPRITE_ONA = os.path.join(BASE_DIR, "ona.png")

COLOR_BG_MENU = (15, 20, 45)
COLOR_BG_SELECT = (20, 20, 30)
COLOR_BG_LEVEL = (30, 40, 30)
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_YELLOW = (255, 220, 90)
COLOR_BUTTON = (60, 70, 110)
COLOR_BUTTON_HOVER = (90, 100, 150)
COLOR_FALLBACK_YA = (70, 110, 200)
COLOR_FALLBACK_ONA = (200, 90, 130)

game_data = {
    "selected_char": None,
}


def load_sprite(path, fallback_color, size=(32, 48)):
    if os.path.isfile(path):
        try:
            return pygame.image.load(path).convert_alpha()
        except pygame.error as e:
            print(f"[Ошибка] Не удалось загрузить '{path}': {e}")
    else:
        print(f"[Предупреждение] Файл не найден: '{path}', используется заглушка.")

    fallback = pygame.Surface(size, pygame.SRCALPHA)
    fallback.fill(fallback_color)
    return fallback


def strip_white_background(surface, distance=0.12):
    """Убирает белый/светлый фон исходных PNG, делая его прозрачным."""
    surface = surface.convert_alpha()
    pixel_array = pygame.PixelArray(surface)
    pixel_array.replace(
        pygame.Color(255, 255, 255),
        pygame.Color(0, 0, 0, 0),
        distance=distance,
    )
    del pixel_array
    return surface


def scale_to_fit(surface, max_size):
    """Масштабирует surface так, чтобы вписать её в max_size без искажения пропорций."""
    src_w, src_h = surface.get_size()
    max_w, max_h = max_size
    scale = min(max_w / src_w, max_h / src_h)
    new_w = max(1, round(src_w * scale))
    new_h = max(1, round(src_h * scale))
    return pygame.transform.scale(surface, (new_w, new_h))


def render_text_outlined(font, text, color, outline_color=COLOR_BLACK, outline_px=1):
    """
    Рендерит текст с тёмной обводкой вокруг букв — на пёстром или тёмном
    фоне такой текст читается сильно лучше, чем просто цветной без контура.
    """
    base = font.render(text, False, color)
    outline = font.render(text, False, outline_color)

    w, h = base.get_size()
    result = pygame.Surface((w + outline_px * 2, h + outline_px * 2), pygame.SRCALPHA)

    for dx in (-outline_px, 0, outline_px):
        for dy in (-outline_px, 0, outline_px):
            if dx == 0 and dy == 0:
                continue
            result.blit(outline, (dx + outline_px, dy + outline_px))

    result.blit(base, (outline_px, outline_px))
    return result


class Button:
    def __init__(self, rect, text, font, base_color=COLOR_BUTTON,
                 hover_color=COLOR_BUTTON_HOVER, text_color=COLOR_WHITE):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.font = font
        self.base_color = base_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.hovered = False

    def update(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)

    def is_clicked(self, event, virtual_mouse_pos):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return self.rect.collidepoint(virtual_mouse_pos)
        return False

    def draw(self, surface):
        color = self.hover_color if self.hovered else self.base_color
        pygame.draw.rect(surface, color, self.rect)
        pygame.draw.rect(surface, COLOR_WHITE, self.rect, 2)

        text_surf = render_text_outlined(self.font, self.text, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)


class BaseState:
    def __init__(self, game):
        self.game = game

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, surface):
        pass


class MenuState(BaseState):
    def __init__(self, game):
        super().__init__(game)
        self.font_title = game.font_big
        self.font_button = game.font_medium

        btn_w, btn_h = 150, 28
        self.start_button = Button(
            rect=(VIRTUAL_WIDTH // 2 - btn_w // 2, 165, btn_w, btn_h),
            text="Начать игру",
            font=self.font_button,
        )

    def handle_event(self, event):
        virtual_pos = self.game.get_virtual_mouse_pos()
        if self.start_button.is_clicked(event, virtual_pos):
            self.game.change_state("CHAR_SELECT")

    def update(self, dt):
        mouse_pos = self.game.get_virtual_mouse_pos()
        self.start_button.update(mouse_pos)

    def draw(self, surface):
        surface.fill(COLOR_BG_MENU)

        title_surf = render_text_outlined(self.font_title, "Это МЫ", COLOR_YELLOW)
        title_rect = title_surf.get_rect(center=(VIRTUAL_WIDTH // 2, 75))
        surface.blit(title_surf, title_rect)

        self.start_button.draw(surface)


class CharSelectState(BaseState):
    def __init__(self, game):
        super().__init__(game)
        self.font_title = game.font_medium
        self.font_label = game.font_medium

        sprite_ya = load_sprite(SPRITE_YA, COLOR_FALLBACK_YA)
        sprite_ona = load_sprite(SPRITE_ONA, COLOR_FALLBACK_ONA)

        sprite_ya = strip_white_background(sprite_ya)
        sprite_ona = strip_white_background(sprite_ona)

        box_size = (72, 96)
        self.sprite_ya = scale_to_fit(sprite_ya, box_size)
        self.sprite_ona = scale_to_fit(sprite_ona, box_size)

        spacing = 60
        total_width = box_size[0] * 2 + spacing
        start_x = (VIRTUAL_WIDTH - total_width) // 2
        y = 100

        self.ya_rect = pygame.Rect(start_x, y, *box_size)
        self.ona_rect = pygame.Rect(start_x + box_size[0] + spacing, y, *box_size)

        self.ya_hovered = False
        self.ona_hovered = False

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_pos = self.game.get_virtual_mouse_pos()
            if self.ya_rect.collidepoint(mouse_pos):
                self._select_character("Егор")
            elif self.ona_rect.collidepoint(mouse_pos):
                self._select_character("Наташа")

    def _select_character(self, name):
        game_data["selected_char"] = name
        self.game.change_state("LEVEL_1")

    def update(self, dt):
        mouse_pos = self.game.get_virtual_mouse_pos()
        self.ya_hovered = self.ya_rect.collidepoint(mouse_pos)
        self.ona_hovered = self.ona_rect.collidepoint(mouse_pos)

    def draw(self, surface):
        surface.fill(COLOR_BG_SELECT)

        title_surf = render_text_outlined(self.font_title, "За кого хотите играть?", COLOR_WHITE)
        title_rect = title_surf.get_rect(center=(VIRTUAL_WIDTH // 2, 30))
        surface.blit(title_surf, title_rect)

        self._draw_character(surface, self.sprite_ya, self.ya_rect, self.ya_hovered, "Егор")
        self._draw_character(surface, self.sprite_ona, self.ona_rect, self.ona_hovered, "Наташа")

    def _draw_character(self, surface, sprite, box_rect, hovered, label):
        sprite_rect = sprite.get_rect(center=box_rect.center)
        draw_surface = sprite
        draw_rect = sprite_rect

        if hovered:
            scale_factor = 1.2
            new_w = round(sprite_rect.width * scale_factor)
            new_h = round(sprite_rect.height * scale_factor)
            draw_surface = pygame.transform.scale(sprite, (new_w, new_h))
            draw_rect = draw_surface.get_rect(center=box_rect.center)

            highlight_rect = draw_rect.inflate(6, 6)
            pygame.draw.rect(surface, COLOR_YELLOW, highlight_rect, 2)

        surface.blit(draw_surface, draw_rect)

        label_surf = render_text_outlined(self.font_label, label, COLOR_WHITE)
        label_rect = label_surf.get_rect(midtop=(box_rect.centerx, box_rect.bottom + 8))
        surface.blit(label_surf, label_rect)


class Level1State(BaseState):
    def __init__(self, game):
        super().__init__(game)
        self.font_text = game.font_medium

        btn_w, btn_h = 120, 28
        self.menu_button = Button(
            rect=(VIRTUAL_WIDTH // 2 - btn_w // 2, VIRTUAL_HEIGHT - 45, btn_w, btn_h),
            text="В меню",
            font=self.font_text,
        )

    def handle_event(self, event):
        virtual_pos = self.game.get_virtual_mouse_pos()
        if self.menu_button.is_clicked(event, virtual_pos):
            self.game.change_state("MENU")

    def update(self, dt):
        mouse_pos = self.game.get_virtual_mouse_pos()
        self.menu_button.update(mouse_pos)

    def draw(self, surface):
        surface.fill(COLOR_BG_LEVEL)

        char_name = game_data["selected_char"] or "???"
        text1 = render_text_outlined(self.font_text, "Уровень 1.", COLOR_WHITE)
        text2 = render_text_outlined(self.font_text, f"Ты играешь за: {char_name}", COLOR_YELLOW)

        surface.blit(text1, text1.get_rect(center=(VIRTUAL_WIDTH // 2, 90)))
        surface.blit(text2, text2.get_rect(center=(VIRTUAL_WIDTH // 2, 120)))

        self.menu_button.draw(surface)


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Это МЫ")

        self.fullscreen = True
        self.window = self._create_fullscreen_window()

        self.virtual_surface = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT))

        self.clock = pygame.time.Clock()
        self.running = True

        # Крупнее исходного, т.к. виртуальный холст теперь 480x270
        self.font_big = pygame.font.SysFont("couriernew", 26, bold=True)
        self.font_medium = pygame.font.SysFont("couriernew", 16, bold=True)
        self.font_small = pygame.font.SysFont("couriernew", 12, bold=True)

        self.state_classes = {
            "MENU": MenuState,
            "CHAR_SELECT": CharSelectState,
            "LEVEL_1": Level1State,
        }

        self.current_state_name = None
        self.current_state = None
        self.change_state("MENU")

    @staticmethod
    def _create_fullscreen_window():
        info = pygame.display.Info()
        return pygame.display.set_mode(
            (info.current_w, info.current_h), pygame.FULLSCREEN
        )

    def change_state(self, state_name):
        if state_name not in self.state_classes:
            raise ValueError(f"Неизвестное состояние: {state_name}")
        self.current_state_name = state_name
        self.current_state = self.state_classes[state_name](self)

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.window = self._create_fullscreen_window()
        else:
            self.window = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))

    def get_scaled_rect(self):
        """Letterbox-прямоугольник для вписывания холста в окно с сохранением пропорций."""
        win_w, win_h = self.window.get_size()
        scale = min(win_w / VIRTUAL_WIDTH, win_h / VIRTUAL_HEIGHT)
        scaled_w = int(VIRTUAL_WIDTH * scale)
        scaled_h = int(VIRTUAL_HEIGHT * scale)
        x = (win_w - scaled_w) // 2
        y = (win_h - scaled_h) // 2
        return pygame.Rect(x, y, scaled_w, scaled_h)

    def get_virtual_mouse_pos(self):
        real_x, real_y = pygame.mouse.get_pos()
        rect = self.get_scaled_rect()

        if rect.width == 0 or rect.height == 0:
            return 0, 0

        rel_x = max(0, min(real_x - rect.x, rect.width - 1))
        rel_y = max(0, min(real_y - rect.y, rect.height - 1))

        virtual_x = int(rel_x / rect.width * VIRTUAL_WIDTH)
        virtual_y = int(rel_y / rect.height * VIRTUAL_HEIGHT)
        return virtual_x, virtual_y

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                else:
                    self.current_state.handle_event(event)

            self.current_state.update(dt)
            self.current_state.draw(self.virtual_surface)

            rect = self.get_scaled_rect()
            scaled_surface = pygame.transform.scale(
                self.virtual_surface, (rect.width, rect.height)
            )
            self.window.fill((0, 0, 0))
            self.window.blit(scaled_surface, rect.topleft)

            pygame.display.flip()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = Game()
    game.run()