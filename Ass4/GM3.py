import json
from pathlib import Path
import random

import pygame

WIDTH = 800
HEIGHT = 300
GROUND_Y = 200
PLAYER_SIZE = 60
PLAYER_X = 100
JUMP_VELOCITY = -15
GRAVITY = 1
OBSTACLE_SPEED = 4
OBSTACLE_START_X = 500
MIN_OBSTACLE_GAP = 150
MAX_OBSTACLE_GAP = 300
OBSTACLE_SIZES = [
    (26, 42),
    (34, 52),
    (44, 34),
    (28, 48),
    (32, 40),
    (24, 50),
]
OBSTACLE_HEIGHTS = [height for _, height in OBSTACLE_SIZES]
SCORE_HISTORY_FILE = Path(__file__).with_name("score_history.json")
OBSTACLE_COLORS = [
    (245, 80, 140),
    (145, 85, 220),
    (40, 175, 200),
    (245, 165, 45),
    (80, 185, 110),
    (230, 90, 90),
]
player_image_path = Path(__file__).with_name("my_photo.png")
if not player_image_path.is_file():
    raise FileNotFoundError(
        f"Player photo not found: {player_image_path}. "
        "Put your photo in the Ass4 folder and name it my_photo.png."
    )

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("K-pop Runner")

player_img = pygame.image.load(str(player_image_path)).convert_alpha()
player_img = pygame.transform.scale(player_img, (PLAYER_SIZE, PLAYER_SIZE))


# File I/O: read score_history.json and validate its saved scores before play.
# Keep the high score at least as large as the best score in the history.
def load_score_history():
    if not SCORE_HISTORY_FILE.exists():
        return {"high_score": 0, "history": []}

    with SCORE_HISTORY_FILE.open(encoding="utf-8") as file:
        score_data = json.load(file)

    if (
        not isinstance(score_data, dict)
        or not isinstance(score_data.get("history"), list)
        or not all(
            isinstance(score, int) and score >= 0
            for score in score_data["history"]
        )
    ):
        raise ValueError(f"Invalid score history format in {SCORE_HISTORY_FILE}")

    high_score = score_data.get("high_score", 0)
    if not isinstance(high_score, int) or high_score < 0:
        raise ValueError(f"Invalid high score in {SCORE_HISTORY_FILE}")

    score_data["high_score"] = max(high_score, max(score_data["history"], default=0))
    return score_data


# File I/O: after a game ends, append its score and write the history and new
# high score back to score_history.json.
def save_completed_score(score_data, score):
    score_data["history"].append(score)
    score_data["high_score"] = max(score_data["high_score"], score)
    with SCORE_HISTORY_FILE.open("w", encoding="utf-8") as file:
        json.dump(score_data, file, indent=4)


def create_obstacles():
    obstacles = []
    obstacle_x = OBSTACLE_START_X
    for width, _ in OBSTACLE_SIZES:
        height = random.choice(OBSTACLE_HEIGHTS)
        obstacles.append(
            pygame.Rect(
                obstacle_x,
                GROUND_Y + PLAYER_SIZE - height,
                width,
                height,
            )
        )
        obstacle_x += width + random.randint(MIN_OBSTACLE_GAP, MAX_OBSTACLE_GAP)
    return obstacles


x = PLAYER_X
y = GROUND_Y
velocity_y = 0
jumping = False
game_over = False
score = 0
score_data = load_score_history()
obstacles = create_obstacles()

clock = pygame.time.Clock()
title_font = pygame.font.Font(None, 36)
message_font = pygame.font.Font(None, 42)
score_font = pygame.font.Font(None, 28)
title = title_font.render("K-pop Runner  |  SPACE to jump", True, (40, 40, 55))

running = True
while running:
    clock.tick(60)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE and not jumping and not game_over:
                jumping = True
                velocity_y = JUMP_VELOCITY
            elif event.key == pygame.K_r and game_over:
                y = GROUND_Y
                velocity_y = 0
                jumping = False
                game_over = False
                score = 0
                obstacles = create_obstacles()

    if not game_over:
        if jumping:
            y += velocity_y
            velocity_y += GRAVITY

            if y >= GROUND_Y:
                y = GROUND_Y
                velocity_y = 0
                jumping = False

        for obstacle in obstacles:
            obstacle.x -= OBSTACLE_SPEED

        for index, obstacle in enumerate(obstacles):
            if obstacle.right < 0:
                previous = obstacles[index - 1]
                score += 1
                width = OBSTACLE_SIZES[index][0]
                height = random.choice(OBSTACLE_HEIGHTS)
                obstacle.size = (width, height)
                obstacle.bottom = GROUND_Y + PLAYER_SIZE
                obstacle.left = previous.right + random.randint(
                    MIN_OBSTACLE_GAP,
                    MAX_OBSTACLE_GAP,
                )

        player_rect = pygame.Rect(x + 15, y + 15, PLAYER_SIZE - 30, PLAYER_SIZE - 15)
        if any(player_rect.colliderect(obstacle) for obstacle in obstacles):
            game_over = True
            save_completed_score(score_data, score)

    screen.fill((250, 248, 255))
    screen.blit(title, (20, 15))
    score_text = score_font.render(
        f"Score: {score}   Best: {score_data['high_score']}",
        True,
        (40, 40, 55),
    )
    screen.blit(score_text, (WIDTH - score_text.get_width() - 20, 20))

    pygame.draw.line(
        screen,
        (45, 45, 55),
        (0, GROUND_Y + PLAYER_SIZE),
        (WIDTH, GROUND_Y + PLAYER_SIZE),
        3,
    )

    for obstacle, color in zip(obstacles, OBSTACLE_COLORS):
        pygame.draw.rect(screen, color, obstacle, border_radius=5)

    screen.blit(player_img, (x, y))

    if game_over:
        message = message_font.render("Game over! Press R to restart", True, (180, 35, 90))
        screen.blit(message, message.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
        recent_scores = ", ".join(
            str(saved_score) for saved_score in score_data["history"][-5:]
        )
        history_message = score_font.render(
            f"Recent scores: {recent_scores}",
            True,
            (70, 65, 85),
        )
        screen.blit(
            history_message,
            history_message.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 38)),
        )

    pygame.display.flip()

pygame.quit()
