
import pygame
import json
import os


# Файл, у якому зберігаються налаштування
SETTINGS_FILE = os.path.join(os.path.dirname(__file__), "settings.json")


# Завантажуємо збережену гучність
def load_settings():

    # Значення за замовчуванням
    default_settings = {
        "music_volume": 0.1,
        "sound_volume": 0.5
    }

    # Якщо файл існує, читаємо налаштування з нього
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
                saved_settings = json.load(file)

            default_settings.update(saved_settings)

        except (json.JSONDecodeError, OSError):
            pass

    return default_settings


# Зберігаємо налаштування у файл
def save_settings(settings):

    with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
        json.dump(settings, file, indent=4)


# Малюємо повзунок гучності
def draw_slider(screen, title, value, y, font, slider_rect, mouse_pos):

    # Напис із назвою та поточною гучністю
    text = font.render(
        f"{title}: {int(value * 100)}%",
        True,
        (255, 255, 255)
    )

    screen.blit(
        text,
        text.get_rect(center=(slider_rect.centerx, y - 25))
    )

    # Колір повзунка
    pygame.draw.rect(
        screen,
        (65, 75, 110),
        slider_rect,
        border_radius=10
    )

    # Заповнена частина повзунка
    filled_width = int(slider_rect.width * value)

    filled_rect = pygame.Rect(
        slider_rect.x,
        slider_rect.y,
        filled_width,
        slider_rect.height
    )

    pygame.draw.rect(
        screen,
        (0, 200, 255),
        filled_rect,
        border_radius=10
    )

    # Кружечок, який пересувається мишкою
    circle_x = slider_rect.x + filled_width

    pygame.draw.circle(
        screen,
        (255, 255, 255),
        (circle_x, slider_rect.centery),
        12
    )


# Відкриваємо сторінку налаштувань
def show_settings(screen, clock, settings, music, sounds):

    WIDTH, HEIGHT = screen.get_size()

    font_title = pygame.font.Font(None, 75)
    font_text = pygame.font.Font(None, 36)
    font_button = pygame.font.Font(None, 42)

    # Створюємо прямокутники повзунків
    music_slider = pygame.Rect(WIDTH // 2 - 150, 250, 300, 12)
    sound_slider = pygame.Rect(WIDTH // 2 - 150, 350, 300, 12)

    # Кнопка повернення
    back_rect = pygame.Rect(WIDTH // 2 - 150, 450, 300, 65)

    # Чи перетягує користувач повзунок
    active_slider = None

    while True:

        mouse_pos = pygame.mouse.get_pos()

        for e in pygame.event.get():

            if e.type == pygame.QUIT:
                save_settings(settings)
                return "exit"

            # Натискання мишки
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:

                if music_slider.inflate(0, 25).collidepoint(e.pos):
                    active_slider = "music"

                elif sound_slider.inflate(0, 25).collidepoint(e.pos):
                    active_slider = "sound"

                elif back_rect.collidepoint(e.pos):
                    save_settings(settings)
                    return "back"

            # Відпускання мишки
            if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                active_slider = None

            # Пересування повзунка
            if e.type == pygame.MOUSEMOTION and active_slider:

                if active_slider == "music":
                    slider = music_slider
                    setting_name = "music_volume"
                else:
                    slider = sound_slider
                    setting_name = "sound_volume"

                # Визначаємо нове значення гучності
                value = (e.pos[0] - slider.x) / slider.width

                # Обмежуємо значення від 0 до 1
                value = max(0, min(1, value))

                settings[setting_name] = value

                # Одразу змінюємо гучність музики
                if active_slider == "music":
                    music.set_volume(value)

                # Одразу змінюємо гучність усіх звуків
                else:
                    for sound in sounds:
                        sound.set_volume(value)

                # Зберігаємо нові значення
                save_settings(settings)

            # Якщо натиснули на повзунок, одразу змінюємо гучність
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:

                if active_slider:
                    if active_slider == "music":
                        slider = music_slider
                        setting_name = "music_volume"
                    else:
                        slider = sound_slider
                        setting_name = "sound_volume"

                    value = (e.pos[0] - slider.x) / slider.width
                    value = max(0, min(1, value))

                    settings[setting_name] = value

                    if active_slider == "music":
                        music.set_volume(value)
                    else:
                        for sound in sounds:
                            sound.set_volume(value)

                    save_settings(settings)

        # Малюємо фон
        screen.fill((20, 25, 45))

        # Заголовок
        title = font_title.render(
            "НАЛАШТУВАННЯ",
            True,
            (0, 220, 255)
        )

        screen.blit(
            title,
            title.get_rect(center=(WIDTH // 2, 130))
        )

        # Повзунок музики
        draw_slider(
            screen,
            "Музика",
            settings["music_volume"],
            250,
            font_text,
            music_slider,
            mouse_pos
        )

        # Повзунок звукових ефектів
        draw_slider(
            screen,
            "Звуки гри",
            settings["sound_volume"],
            350,
            font_text,
            sound_slider,
            mouse_pos
        )

        # Кнопка НАЗАД
        if back_rect.collidepoint(mouse_pos):
            color = (120, 50, 220)
        else:
            color = (35, 45, 120)

        pygame.draw.rect(
            screen,
            color,
            back_rect,
            border_radius=15
        )

        pygame.draw.rect(
            screen,
            (0, 200, 255),
            back_rect,
            3,
            border_radius=15
        )

        button_text = font_button.render(
            "НАЗАД",
            True,
            (255, 255, 255)
        )

        screen.blit(
            button_text,
            button_text.get_rect(center=back_rect.center)
        )

        pygame.display.update()
        clock.tick(60)
