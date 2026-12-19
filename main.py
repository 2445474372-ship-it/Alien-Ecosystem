import pygame
from pathlib import Path
from ecosystem import Ecosystem
from ui import draw_interface, SLIDERS, slider_at, slider_value

pygame.init()
WIDTH, HEIGHT = 1120, 835
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("外星生态系统与生物演化模拟器")
clock = pygame.time.Clock()

params = {item[0]: item[4] for item in SLIDERS}
ecosystem = Ecosystem(params=params)
running, paused, speed = True, True, 1
dragging = None
def load_ui_font(size):
    # Windows 优先使用微软雅黑文件；其他系统回退到系统默认字体。
    candidates = ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/msyh.ttf"]
    for candidate in candidates:
        if Path(candidate).exists():
            try:
                return pygame.font.Font(candidate, size)
            except pygame.error:
                pass
    return pygame.font.SysFont(None, size)

font = load_ui_font(20)
small_font = load_ui_font(15)

while running:
    clock.tick(60)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE: paused = not paused
            elif event.key == pygame.K_r:
                ecosystem = Ecosystem(params=params); paused = True
            elif event.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS): speed = min(8, speed+1)
            elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS): speed = max(1, speed-1)
            elif event.key == pygame.K_s:
                ecosystem.logger.export_csv(); print("实验数据已导出到 data/simulation.csv")
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            key = slider_at(event.pos)
            if key:
                dragging = key
                params[key] = slider_value(key, event.pos[0])
                if key == "temperature": ecosystem.environment.change_conditions(temperature=params[key])
                elif key == "water": ecosystem.environment.change_conditions(water=params[key])
            else:
                x, y = event.pos
                if 780 <= x <= 920 and 740 <= y <= 770: paused = not paused
                elif 935 <= x <= 1075 and 740 <= y <= 770:
                    ecosystem = Ecosystem(params=params); paused = True
        elif event.type == pygame.MOUSEMOTION and dragging:
            params[dragging] = slider_value(dragging, event.pos[0])
            if dragging == "temperature": ecosystem.environment.change_conditions(temperature=params[dragging])
            elif dragging == "water": ecosystem.environment.change_conditions(water=params[dragging])
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            dragging = None
    if not paused:
        for _ in range(speed): ecosystem.step()
    draw_interface(screen, ecosystem, paused, speed, font, small_font, params)
    pygame.display.flip()
pygame.quit()
