import pygame
import sys
import random
import json
import os
#инициализация Pygame
pygame.init()
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("игра лови кошку")
clock = pygame.time.Clock()

#Шрифты и цвета
font_big = pygame.font.Font(None, 64)
font_med = pygame.font.Font(None, 40)
font_small = pygame.font.Font(None, 28)
BG_COLOR = (30, 35, 45)
BTN_COLOR = (70, 80, 100)
BTN_HOVER = (100, 150, 220)
WHITE = (255, 255, 255)
GREEN = (80, 200, 120)
RED = (220, 80, 80)
RECORDS_FILE = "records.json"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
def load_sprite(filename, size, fallback_color):
    # Ищем файл в папке со скриптом
    path = os.path.join(BASE_DIR, filename) 
    if os.path.exists(path):
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(img, size)
    else:
        print(f"Внимание: Файл {path} не найден!")
        surf = pygame.Surface(size)
        surf.fill(fallback_color)
        return surf
basket_img = load_sprite("basket.png", (110, 60), (255, 120, 200))
good_img = load_sprite("good.png", (70, 70), GREEN)
bad_img = load_sprite("bad.png", (70, 70), RED)
background_img = load_sprite("background.png", (WIDTH, HEIGHT), BG_COLOR)
def load_records():
    if not os.path.exists(RECORDS_FILE):
        return []
    try:
        with open(RECORDS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []
def save_record(name, new_score):
    records = load_records()
    records.append({"name": name.strip() or "Игрок", "score": new_score})
    # Сортируем по убыванию очков и оставляем топ-10
    records = sorted(records, key=lambda x: x["score"], reverse=True)[:10]
    with open(RECORDS_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=4)
buttons_data = [
    {"text": "Играть", "action": "game"},
    {"text": "Рекорды", "action": "records"},
    {"text": "Правила", "action": "rules"},
    {"text": "Выход", "action": "quit"},
]
buttons = []
for i, item in enumerate(buttons_data):
    rect = pygame.Rect(0, 0, 280, 60)
    rect.center = (WIDTH // 2, 230 + i * 80)
    buttons.append({"text": item["text"], "action": item["action"], "rect": rect})
selected_index = 0
state = "menu"  # "menu", "game", "records", "rules", "gameover"
basket_rect = basket_img.get_rect(midbottom=(WIDTH // 2, HEIGHT - 20))
basket_speed = 9
score = 0
lives = 3
level = 1
paused = False
items = []  # Список падающих предметов: {"rect": Rect, "type": "good"/"bad"}
spawn_timer = 0
player_name = ""
def reset_game():
    global score, lives, level, paused, items, spawn_timer, player_name
    score = 0
    lives = 3
    level = 1
    paused = False
    items = []
    spawn_timer = 0
    player_name = ""
    basket_rect.midbottom = (WIDTH // 2, HEIGHT - 20)
running = True
while running:
    clock.tick(60)
    mouse_pos = pygame.mouse.get_pos()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # СОБЫТИЯ В МЕНЮ
        if state == "menu":
            if event.type == pygame.MOUSEMOTION:
                for i, btn in enumerate(buttons):
                    if btn["rect"].collidepoint(mouse_pos):
                        selected_index = i
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for btn in buttons:
                    if btn["rect"].collidepoint(mouse_pos):
                        if btn["action"] == "quit":
                            running = False
                        elif btn["action"] == "game":
                            reset_game()
                            state = "game"
                        else:
                            state = btn["action"]
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    selected_index = (selected_index - 1) % len(buttons)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected_index = (selected_index + 1) % len(buttons)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    action = buttons[selected_index]["action"]
                    if action == "quit":
                        running = False
                    elif action == "game":
                        reset_game()
                        state = "game"
                    else:
                        state = action
        elif state == "game":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    paused = not paused  # Пауза по пробелу
                elif event.key == pygame.K_ESCAPE:
                    state = "menu"
            # Управление мышью (если мышь двигается внутри окна и игра не на паузе)
            if event.type == pygame.MOUSEMOTION and not paused:
                basket_rect.centerx = event.pos[0]
        elif state == "gameover":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    save_record(player_name, score)
                    state = "records"
                elif event.key == pygame.K_BACKSPACE:
                    player_name = player_name[:-1]
                else:
                    if len(player_name) < 15 and event.unicode.isprintable():
                        player_name += event.unicode
        elif state in ("records", "rules"):
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                state = "menu"
    if state == "game" and not paused:
        # Управление корзиной с клавиатуры (Стрелки и A/D)
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            basket_rect.x -= basket_speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            basket_rect.x += basket_speed
        # Не даём корзине уехать за края экрана
        basket_rect.clamp_ip(screen.get_rect())
        # Расчёт уровня и скорости падения (каждые 10 очков +1 уровень)
        level = score // 10 + 1
        fall_speed = 4 + (level - 1) * 1.2
        # Создание новых предметов
        spawn_timer += 1
        if spawn_timer >= max(20, 50 - level * 3):  # С уровнем предметы падают чаще
            spawn_timer = 0
            item_type = "good" if random.random() < 0.7 else "bad"
            img = good_img if item_type == "good" else bad_img
            rect = img.get_rect(midtop=(random.randint(30, WIDTH - 30), -50))
            items.append({"rect": rect, "type": item_type})
        # Движение предметов и проверка столкновений (Rect)
        for item in items[:]:
            item["rect"].y += fall_speed
            # Столкновение с корзиной
            if item["rect"].colliderect(basket_rect):
                if item["type"] == "good":
                    score += 1
                else:
                    lives -= 1
                items.remove(item)
            # Предмет упал за нижний край экрана
            elif item["rect"].top > HEIGHT:
                items.remove(item)
        # Проверка поражения
        if lives <= 0:
            state = "gameover"
    screen.blit(background_img, (0, 0))
    if state == "menu":
        title = font_big.render("поймай кошку", True, WHITE)
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 110)))
        for i, btn in enumerate(buttons):
            color = BTN_HOVER if i == selected_index else BTN_COLOR
            pygame.draw.rect(screen, color, btn["rect"], border_radius=12)
            txt = font_med.render(btn["text"], True, WHITE)
            screen.blit(txt, txt.get_rect(center=btn["rect"].center))
    elif state == "game":
        screen.blit(basket_img, basket_rect)
        for item in items:
            img = good_img if item["type"] == "good" else bad_img
            screen.blit(img, item["rect"])
        # Интерфейс: Счёт, Уровень, Жизни
        hud = font_small.render(f"Счёт: {score}   |   Уровень: {level}   |   Жизни: {lives}", True, WHITE)
        screen.blit(hud, (20, 15))
        if paused:
            pause_txt = font_big.render("ПАУЗА (Пробел — продолжить)", True, WHITE)
            screen.blit(pause_txt, pause_txt.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
    elif state == "gameover":
        over_txt = font_big.render("ИГРА ОКОНЧЕНА!", True, RED)
        score_txt = font_med.render(f"Ваш результат: {score}", True, WHITE)
        prompt_txt = font_small.render("Введите имя и нажмите Enter:", True, WHITE)
        name_txt = font_med.render(player_name + "|", True, GREEN)
        screen.blit(over_txt, over_txt.get_rect(center=(WIDTH // 2, 160)))
        screen.blit(score_txt, score_txt.get_rect(center=(WIDTH // 2, 230)))
        screen.blit(prompt_txt, prompt_txt.get_rect(center=(WIDTH // 2, 310)))
        screen.blit(name_txt, name_txt.get_rect(center=(WIDTH // 2, 360)))
    elif state == "records":
        title = font_big.render("ТОП-10 РЕКОРДОВ", True, WHITE)
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 70)))
        records = load_records()
        if not records:
            empty = font_med.render("Пока нет записей", True, WHITE)
            screen.blit(empty, empty.get_rect(center=(WIDTH // 2, 250)))
        else:
            for i, rec in enumerate(records):
                line = font_small.render(f"{i + 1}. {rec['name']} — {rec['score']}", True, WHITE)
                screen.blit(line, (WIDTH // 2 - 120, 140 + i * 38))
        hint = font_small.render("Нажмите ESC для возврата в меню", True, (180, 180, 180))
        screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT - 35)))
    elif state == "rules":
        title = font_big.render("ПРАВИЛА ИГРЫ", True, WHITE)
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 100)))
        rules_lines = [
            "Ловите полезные предметы (+1 очко) и избегайте вредных (-1 жизнь).",
            "Управление корзиной: Стрелки, клавиши A/D или мышь.",
            "Каждые 10 очков уровень и скорость падения растут.",
            "Нажмите ПРОБЕЛ во время игры, чтобы поставить на паузу.",
            "Нажмите ESC для возврата в меню."
        ]
        for i, line in enumerate(rules_lines):
            txt = font_small.render(line, True, WHITE)
            screen.blit(txt, txt.get_rect(center=(WIDTH // 2, 200 + i * 45)))
    pygame.display.flip()
pygame.quit()
sys.exit()