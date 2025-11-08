import pygame
import sys
import random
import math

WIDTH, HEIGHT = 480, 640
FPS = 60

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pancake Tower")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 34)

# 落下速度（ゆるめ）
BASE_FALL_SPEED = 3.0
FALL_SPEED_STEP = 0.08

# 軽いパンケーキに合わせる重力
GRAVITY = 0.65

PANCAKE_W = 140
PANCAKE_H = 28


class Pancake:
    def __init__(self, x, y, w=PANCAKE_W, h=PANCAKE_H, color=(230, 190, 120)):
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.color = color
        self.state = "fall"   # "fall", "land", "queued_drop", "drop", "grounded"
        self.vy = 0.0
        self.vx = 0.0
        self.fall_delay = 0

    def draw(self, surface, camera_y, wobble_x=0.0):
        surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        pygame.draw.rect(surf, self.color, (0, 0, self.w, self.h), border_radius=10)
        r = surf.get_rect(center=(self.x + wobble_x, self.y - camera_y))
        surface.blit(surf, r.topleft)

    def update(self, ground_y):
        if self.state == "fall":
            self.y += self.vy

        elif self.state == "queued_drop":
            self.fall_delay -= 1
            if self.fall_delay <= 0:
                self.state = "drop"

        elif self.state == "drop":
            self.x += self.vx
            self.y += self.vy
            self.vy += GRAVITY
            # 地面で止める
            if self.y + self.h // 2 >= ground_y:
                self.y = ground_y - self.h // 2
                self.vy = 0
                self.vx *= 0.4
                self.state = "grounded"

        elif self.state == "grounded":
            self.x += self.vx
            self.vx *= 0.85


def main():
    score = 0
    high_score = 0
    fall_speed = BASE_FALL_SPEED
    game_over = False

    # 皿
    plate_x = WIDTH // 2
    plate_y = HEIGHT - 60
    plate_w = 190
    plate_h = 30

    # カメラ
    camera_y = 0.0
    camera_speed = 4.0

    landed = []

    tower_falling = False
    fall_dir = 0

    # 見た目用ぐらつき
    wobble_phase = 0.0

    def spawn_pancake():
        x = random.randint(70, WIDTH - 70)
        p = Pancake(x, camera_y - 90)
        p.vy = fall_speed
        return p

    current = spawn_pancake()
    move_speed = 8

    while True:
        ground_y = HEIGHT - 40 - camera_y

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if game_over and event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                score = 0
                fall_speed = BASE_FALL_SPEED
                game_over = False
                plate_x = WIDTH // 2
                landed = []
                camera_y = 0.0
                tower_falling = False
                fall_dir = 0
                wobble_phase = 0.0
                current = spawn_pancake()

        # 操作
        keys = pygame.key.get_pressed()
        if not game_over and not tower_falling:
            old_plate_x = plate_x
            if keys[pygame.K_LEFT]:
                plate_x -= move_speed
            if keys[pygame.K_RIGHT]:
                plate_x += move_speed
            plate_x = max(50, min(WIDTH - 50, plate_x))
            # 皿を動かした分タワーも動かす
            dxp = plate_x - old_plate_x
            if abs(dxp) > 0:
                for p in landed:
                    p.x += dxp

        # 通常プレイ中
        if not game_over and not tower_falling:
            current.update(ground_y)

            target_y = plate_y - plate_h // 2
            if landed:
                target_y = landed[-1].y - landed[-1].h // 2

            if current.state == "fall" and current.y + current.h // 2 >= target_y:
                current.y = target_y - current.h // 2
                current.state = "land"

                base_x = plate_x if not landed else landed[-1].x
                dx = current.x - base_x

                # ここはシビアなまま
                allow = (current.w + PANCAKE_W) * 0.6
                if abs(dx) > allow:
                    game_over = True
                    if score > high_score:
                        high_score = score
                else:
                    landed.append(current)
                    score += 1
                    fall_speed += FALL_SPEED_STEP

                    # 重心を見る
                    total_w = 0.0
                    weighted_x = 0.0
                    for i, p in enumerate(landed):
                        w = 1.0 + i * 0.12
                        total_w += w
                        weighted_x += p.x * w
                    tower_center_x = weighted_x / total_w
                    tower_offset = tower_center_x - plate_x  # +で右

                    # ★ここをほんの少しだけ厳しくした
                    base_allow = 60
                    current_allow = max(22, base_allow - len(landed) * 1.3)

                    if abs(tower_offset) > current_allow:
                        # 崩れ開始
                        tower_falling = True
                        fall_dir = 1 if tower_offset > 0 else -1

                        # 上から順＋ランダムでバラす
                        for order, p in enumerate(reversed(landed)):
                            if p.state not in ("drop", "grounded"):
                                p.state = "queued_drop"
                                base_delay = order * 4
                                rnd = random.randint(0, 10)
                                p.fall_delay = base_delay + rnd
                                p.vx = fall_dir * (2.1 + order * 0.03)
                                p.vy = 0.8 + order * 0.02
                    else:
                        # 安定なら次を出す
                        current = spawn_pancake()
                        current.vy = fall_speed

        # 崩れ中
        if tower_falling and not game_over:
            all_settled = True
            for p in landed:
                p.update(ground_y)
                if p.state not in ("grounded",):
                    all_settled = False
            if all_settled:
                tower_falling = False
                game_over = True
                if score > high_score:
                    high_score = score

        # カメラ追従
        if landed and not tower_falling:
            top = landed[-1]
            desired = top.y - HEIGHT * 0.35
            if desired < camera_y:
                camera_y -= camera_speed
                if camera_y < desired:
                    camera_y = desired

        # 見た目用ぐらぐら
        wobble_phase += 0.03
        wobble_amp = 0.6

        # ===== 描画 =====
        screen.fill((245, 235, 225))

        pygame.draw.rect(screen, (210, 190, 170), (0, ground_y, WIDTH, HEIGHT - ground_y))

        # 白い皿
        plate_rect = pygame.Rect(
            plate_x - plate_w // 2,
            plate_y - plate_h // 2 - camera_y,
            plate_w,
            plate_h
        )
        pygame.draw.rect(screen, (252, 250, 248), plate_rect, border_radius=12)
        pygame.draw.rect(screen, (225, 222, 220), plate_rect, width=2, border_radius=12)

        # タワー描画
        for idx, p in enumerate(landed):
            if not tower_falling and p.state not in ("queued_drop", "drop", "grounded"):
                p.update(ground_y)
            wobble_x = math.sin(wobble_phase + idx * 0.5) * wobble_amp
            p.draw(screen, camera_y, wobble_x)

        # 次があるときだけ描く
        if not game_over and not tower_falling:
            current.draw(screen, camera_y)

        # スコア
        score_surf = font.render(f"Score: {score}", True, (80, 60, 40))
        screen.blit(score_surf, (20, 20))
        hs_surf = font.render(f"High: {high_score}", True, (120, 90, 50))
        screen.blit(hs_surf, (20, 52))

        if game_over:
            over_surf = font.render("GAME OVER  (R to restart)", True, (180, 40, 40))
            r = over_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2))
            screen.blit(over_surf, r.topleft)

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
