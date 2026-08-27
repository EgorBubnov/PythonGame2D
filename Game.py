"""
"Это МЫ" — 2D пиксельная мини-игра.
Состояния: MENU -> CHAR_SELECT -> LEVEL_1.
Чтобы добавить LEVEL_2/LEVEL_3: создать класс по образцу Level1State
и добавить его в Game.state_classes.
"""

import sys
import os
import math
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
    "selected_sprite_raw": None,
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


def wrap_text(text, font, max_width):
    """Разбивает текст на строки по словам так, чтобы каждая строка помещалась в max_width."""
    words = text.split(" ")
    lines = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if font.size(candidate)[0] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# 7x6 пиксельная маска сердца, используется и для HUD-иконки, и для сердечек на уровне
HEART_PATTERN = [
    ".##.##.",
    "#######",
    "#######",
    ".#####.",
    "..###..",
    "...#...",
]


def draw_pixel_heart(surface, top_left, color, pixel_size=2):
    x0, y0 = top_left
    for row, line in enumerate(HEART_PATTERN):
        for col, ch in enumerate(line):
            if ch == "#":
                rect = pygame.Rect(
                    x0 + col * pixel_size,
                    y0 + row * pixel_size,
                    pixel_size,
                    pixel_size,
                )
                pygame.draw.rect(surface, color, rect)


def heart_size(pixel_size=2):
    return len(HEART_PATTERN[0]) * pixel_size, len(HEART_PATTERN) * pixel_size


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

        # Полноразмерные версии без фона храним отдельно —
        # Level1 возьмёт их из game_data и отмасштабирует под хитбокс игрока
        self._raw_ya = sprite_ya
        self._raw_ona = sprite_ona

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
        game_data["selected_sprite_raw"] = self._raw_ya if name == "Егор" else self._raw_ona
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


HEART_COLOR = (230, 50, 70)
HEART_BOB_SPEED = 3.0
HEART_BOB_AMPLITUDE = 3


class Heart:
    def __init__(self, x, y):
        self.base_x = x
        self.base_y = y
        self.collected = False
        self.time = 0.0
        self.pixel_size = 2
        w, h = heart_size(self.pixel_size)
        # rect для коллизии остаётся статичным — покачивание чисто визуальное
        self.rect = pygame.Rect(x - w // 2, y - h // 2, w, h)

    def update(self, dt):
        self.time += dt

    def draw(self, surface, camera_x):
        if self.collected:
            return
        bob = math.sin(self.time * HEART_BOB_SPEED) * HEART_BOB_AMPLITUDE
        top_left = (self.rect.x - camera_x, self.rect.y + bob)
        draw_pixel_heart(surface, top_left, HEART_COLOR, self.pixel_size)


PLAYER_WIDTH, PLAYER_HEIGHT = 16, 24
# Хитбокс для физики остаётся маленьким для чёткого платформинга,
# а спрайт рисуется крупнее и отдельно — иначе "она" из-за других
# пропорций исходного PNG вписывалась в тот же бокс мельче, чем "он"
PLAYER_VISUAL_SIZE = (30, 30)
MOVE_SPEED = 100
GRAVITY = 650
JUMP_SPEED = -230
MAX_FALL_SPEED = 400


class Player:
    def __init__(self, x, y, sprite):
        self.start_x = x
        self.start_y = y
        self.rect = pygame.Rect(x, y, PLAYER_WIDTH, PLAYER_HEIGHT)
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.facing_left = False

        fitted = scale_to_fit(sprite, PLAYER_VISUAL_SIZE)
        self.sprite = fitted
        self.sprite_flipped = pygame.transform.flip(fitted, True, False)

    def respawn(self):
        self.rect.x = self.start_x
        self.rect.y = self.start_y
        self.vx = 0.0
        self.vy = 0.0

    def update(self, dt, keys, platforms, level_width, level_height):
        self.vx = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.vx = -MOVE_SPEED
            self.facing_left = True
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.vx = MOVE_SPEED
            self.facing_left = False

        if (keys[pygame.K_SPACE] or keys[pygame.K_w] or keys[pygame.K_UP]) and self.on_ground:
            self.vy = JUMP_SPEED
            self.on_ground = False

        self.vy = min(self.vy + GRAVITY * dt, MAX_FALL_SPEED)

        self._move_x(self.vx * dt, platforms)
        self._move_y(self.vy * dt, platforms)

        self.rect.x = max(0, min(self.rect.x, level_width - self.rect.width))

        if self.rect.top > level_height:
            self.respawn()

    def _move_x(self, dx, platforms):
        self.rect.x += round(dx)
        if dx == 0:
            return
        for plat in platforms:
            if self.rect.colliderect(plat):
                if dx > 0:
                    self.rect.right = plat.left
                elif dx < 0:
                    self.rect.left = plat.right

    def _move_y(self, dy, platforms):
        self.rect.y += round(dy)
        self.on_ground = False
        if dy == 0:
            return
        for plat in platforms:
            if self.rect.colliderect(plat):
                if dy > 0:
                    self.rect.bottom = plat.top
                    self.on_ground = True
                    self.vy = 0.0
                elif dy < 0:
                    self.rect.top = plat.bottom
                    self.vy = 0.0

    def draw(self, surface, camera_x):
        sprite = self.sprite_flipped if self.facing_left else self.sprite
        draw_rect = sprite.get_rect(
            midbottom=(self.rect.centerx - camera_x, self.rect.bottom)
        )
        surface.blit(sprite, draw_rect)


class Level1State(BaseState):
    LEVEL_WIDTH = 960
    LEVEL_HEIGHT = VIRTUAL_HEIGHT
    GROUND_Y = VIRTUAL_HEIGHT - 30
    GROUND_HEIGHT = 30
    TOTAL_HEARTS = 9

    def __init__(self, game):
        super().__init__(game)
        self.font_hud = game.font_small
        self.font_popup_title = game.font_medium
        self.font_popup_text = game.font_small

        # Земля с двумя пропастями + летающие платформы
        ground = self.GROUND_Y
        self.ground_rects = [
            pygame.Rect(0, ground, 260, self.GROUND_HEIGHT),
            pygame.Rect(300, ground, 220, self.GROUND_HEIGHT),
            pygame.Rect(560, ground, self.LEVEL_WIDTH - 560, self.GROUND_HEIGHT),
        ]
        self.floating_rects = [
            pygame.Rect(60, 200, 60, 12),
            pygame.Rect(150, 165, 60, 12),
            pygame.Rect(330, 205, 60, 12),
            pygame.Rect(420, 170, 50, 12),
            pygame.Rect(600, 200, 60, 12),
            pygame.Rect(700, 165, 60, 12),
            pygame.Rect(800, 200, 50, 12),
            pygame.Rect(860, 165, 50, 12),
        ]
        self.platforms = self.ground_rects + self.floating_rects

        heart_positions = [
            (150, ground - 14),
            (90, 186), (180, 151),
            (360, 191), (445, 156),
            (630, 186), (730, 151),
            (825, 186), (885, 151),
        ]
        self.hearts = [Heart(x, y) for x, y in heart_positions]

        self.finish_rect = pygame.Rect(self.LEVEL_WIDTH - 40, ground - 60, 30, 60)
        self.level_complete = False
        self.popup_time = 0.0

        sprite = game_data.get("selected_sprite_raw")
        if sprite is None:
            sprite = load_sprite(SPRITE_YA, COLOR_FALLBACK_YA)
            sprite = strip_white_background(sprite)

        start_x, start_y = 20, ground - PLAYER_HEIGHT
        self.player = Player(start_x, start_y, sprite)
        self.camera_x = 0

        popup_w, popup_h = 320, 150
        self.popup_rect = pygame.Rect(
            (VIRTUAL_WIDTH - popup_w) // 2, (VIRTUAL_HEIGHT - popup_h) // 2, popup_w, popup_h
        )
        btn_w, btn_h = 120, 26
        self.next_button = Button(
            rect=(self.popup_rect.centerx - btn_w // 2, self.popup_rect.bottom - btn_h - 14, btn_w, btn_h),
            text="Дальше",
            font=self.font_popup_text,
        )

    @property
    def collected_count(self):
        return sum(1 for h in self.hearts if h.collected)

    def handle_event(self, event):
        if not self.level_complete:
            return

        virtual_pos = self.game.get_virtual_mouse_pos()
        if self.next_button.is_clicked(event, virtual_pos):
            self.game.change_state("LEVEL_2")
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self.game.change_state("LEVEL_2")

    def update(self, dt):
        if self.level_complete:
            self.popup_time += dt
            mouse_pos = self.game.get_virtual_mouse_pos()
            self.next_button.update(mouse_pos)
            return

        keys = pygame.key.get_pressed()
        self.player.update(dt, keys, self.platforms, self.LEVEL_WIDTH, self.LEVEL_HEIGHT)

        for heart in self.hearts:
            heart.update(dt)
            if not heart.collected and self.player.rect.colliderect(heart.rect):
                heart.collected = True

        self.camera_x = self.player.rect.centerx - VIRTUAL_WIDTH // 2
        self.camera_x = max(0, min(self.camera_x, self.LEVEL_WIDTH - VIRTUAL_WIDTH))

        if self.collected_count >= self.TOTAL_HEARTS and self.player.rect.colliderect(self.finish_rect):
            self.level_complete = True

    def draw(self, surface):
        surface.fill(COLOR_BG_LEVEL)

        for rect in self.platforms:
            self._draw_platform(surface, rect)

        self._draw_finish(surface)

        for heart in self.hearts:
            heart.draw(surface, self.camera_x)

        self.player.draw(surface, self.camera_x)

        self._draw_hud(surface)

        if self.level_complete:
            self._draw_popup(surface)

    def _draw_platform(self, surface, rect):
        r = pygame.Rect(rect.x - self.camera_x, rect.y, rect.width, rect.height)
        if r.right < 0 or r.left > VIRTUAL_WIDTH:
            return
        pygame.draw.rect(surface, (101, 67, 33), r)
        grass = pygame.Rect(r.x, r.y, r.width, 4)
        pygame.draw.rect(surface, (86, 168, 79), grass)

    def _draw_finish(self, surface):
        active = self.collected_count >= self.TOTAL_HEARTS
        r = pygame.Rect(
            self.finish_rect.x - self.camera_x, self.finish_rect.y,
            self.finish_rect.width, self.finish_rect.height,
        )
        color = COLOR_YELLOW if active else (70, 70, 80)
        pygame.draw.rect(surface, color, r)
        pygame.draw.rect(surface, COLOR_WHITE, r, 2)

    def _draw_hud(self, surface):
        panel = pygame.Rect(6, 6, 130, 26)
        panel_surf = pygame.Surface(panel.size, pygame.SRCALPHA)
        panel_surf.fill((0, 0, 0, 140))
        surface.blit(panel_surf, panel.topleft)

        draw_pixel_heart(surface, (panel.x + 8, panel.y + 7), HEART_COLOR, pixel_size=2)

        text = render_text_outlined(
            self.font_hud, f"Собрано: {self.collected_count} / {self.TOTAL_HEARTS}", COLOR_WHITE
        )
        surface.blit(text, (panel.x + 28, panel.y + 5))

    def _draw_popup(self, surface):
        overlay = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        surface.blit(overlay, (0, 0))

        pygame.draw.rect(surface, (40, 40, 60), self.popup_rect)
        pygame.draw.rect(surface, COLOR_WHITE, self.popup_rect, 2)

        message = "Первый месяц за месяцем — и так уже 9! Уровень 1 пройден!"
        lines = wrap_text(message, self.font_popup_text, self.popup_rect.width - 30)

        y = self.popup_rect.y + 20
        for line in lines:
            line_surf = render_text_outlined(self.font_popup_text, line, COLOR_YELLOW)
            line_rect = line_surf.get_rect(midtop=(self.popup_rect.centerx, y))
            surface.blit(line_surf, line_rect)
            y += line_surf.get_height() + 4

        self.next_button.draw(surface)


class Level2State(BaseState):
    """Заглушка — сюда пойдёт следующий уровень."""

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
        text = render_text_outlined(self.font_text, "Уровень 2 (скоро)", COLOR_WHITE)
        surface.blit(text, text.get_rect(center=(VIRTUAL_WIDTH // 2, 100)))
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
            "LEVEL_2": Level2State,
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
