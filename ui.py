import pygame

BG = (18, 25, 34)
PANEL = (29, 39, 51)
GRID = (42, 55, 67)
PLANT = (104, 190, 112)
WHITE = (235, 240, 245)
MUTED = (165, 178, 190)
COLORS = {"swift": (90, 190, 255), "tolerant": (255, 205, 90), "predator": (235, 105, 120)}

# key, display name, min, max, default, format
SLIDERS = [
    ("temperature", "温度 (°C)", -20, 60, 25, "{:.0f}"),
    ("water", "水资源 (%)", 0, 100, 70, "{:.0f}"),
    ("plants", "初始植物数量", 0, 500, 260, "{:.0f}"),
    ("regrow", "植物再生速度 (%)", 0, 20, 10.0, "{:.1f}"),
    ("swift", "迅捷型初始数量", 0, 50, 4, "{:.0f}"),
    ("tolerant", "耐受型初始数量", 0, 50, 3, "{:.0f}"),
    ("predator", "捕食者初始数量", 0, 50, 3, "{:.0f}"),
    ("mutation", "变异概率 (%)", 0, 100, 12, "{:.0f}"),
]
TRACK_X1, TRACK_X2 = 790, 1055
SLIDER_START_Y, SLIDER_GAP = 235, 53

def label(screen, text, x, y, font, color=WHITE):
    screen.blit(font.render(str(text), True, color), (x, y))

def slider_at(pos):
    x, y = pos
    if not TRACK_X1 - 8 <= x <= TRACK_X2 + 8:
        return None
    for i, item in enumerate(SLIDERS):
        track_y = SLIDER_START_Y + i * SLIDER_GAP + 27
        if abs(y - track_y) <= 13:
            return item[0]
    return None

def slider_value(key, x):
    item = next(s for s in SLIDERS if s[0] == key)
    ratio = max(0.0, min(1.0, (x - TRACK_X1) / (TRACK_X2 - TRACK_X1)))
    value = item[2] + ratio * (item[3] - item[2])
    return round(value) if key in ("plants", "swift", "tolerant", "predator", "temperature", "water", "mutation") else round(value, 1)

def draw_interface(screen, eco, paused, speed, font, small, params, message=""):
    screen.fill(BG)
    label(screen, "外星生态系统与生物演化模拟器", 25, 17, font)
    label(screen, f"Tick: {eco.tick}", 620, 23, small)
    label(screen, message, 750, 23, small, (190, 220, 255))
    map_rect = pygame.Rect(25, 60, 700, 720)
    pygame.draw.rect(screen, (22, 34, 39), map_rect, border_radius=8)
    cell_w, cell_h = map_rect.width / eco.width, map_rect.height / eco.height
    for i in range(0, eco.width + 1, 5):
        x = map_rect.x + i * cell_w
        pygame.draw.line(screen, GRID, (x, map_rect.y), (x, map_rect.bottom), 1)
    for j in range(0, eco.height + 1, 5):
        y = map_rect.y + j * cell_h
        pygame.draw.line(screen, GRID, (map_rect.x, y), (map_rect.right, y), 1)
    for px, py in eco.environment.plants:
        pygame.draw.circle(screen, PLANT, (int(map_rect.x+(px+.5)*cell_w), int(map_rect.y+(py+.5)*cell_h)), 2)
    for o in eco.organisms:
        x, y = int(map_rect.x+o.x*cell_w), int(map_rect.y+o.y*cell_h)
        color = COLORS[o.species]
        if o.species == "swift": pygame.draw.circle(screen, color, (x, y), 5)
        elif o.species == "tolerant": pygame.draw.polygon(screen, color, [(x,y-7),(x-6,y+5),(x+6,y+5)])
        else: pygame.draw.rect(screen, color, (x-5,y-5,10,10))
        # 白色外环表示该个体出生时发生过变异；无外环表示未发生新变异。
        if o.mutated:
            pygame.draw.circle(screen, (245, 245, 255), (x, y), 9, 2)

    pygame.draw.rect(screen, PANEL, (750, 60, 345, 720), border_radius=8)
    counts = eco.counts()
    label(screen, "种群统计", 775, 78, font)
    label(screen, f"● 迅捷型：{counts['swift']}", 780, 115, small, COLORS['swift'])
    label(screen, f"▲ 耐受型：{counts['tolerant']}", 900, 115, small, COLORS['tolerant'])
    label(screen, f"■ 捕食者：{counts['predator']}", 780, 137, small, COLORS['predator'])
    label(screen, f"动物总数：{sum(counts.values())}    植物：{len(eco.environment.plants)}", 780, 160, small)
    mutated_alive = sum(1 for o in eco.organisms if o.mutated)
    label(screen, f"变异后代存活：{mutated_alive}  |  累计变异出生：{eco.mutation_births_total}", 780, 180, small, (190, 220, 255))
    label(screen, "环境与初始条件（拖动滑块）", 775, 205, font)
    for i, (key, title, minimum, maximum, default, fmt) in enumerate(SLIDERS):
        y = SLIDER_START_Y + i * SLIDER_GAP
        value = params[key]
        label(screen, f"{title}：{fmt.format(value)}", 780, y, small)
        pygame.draw.line(screen, GRID, (TRACK_X1, y+27), (TRACK_X2, y+27), 5)
        ratio = (value-minimum)/(maximum-minimum) if maximum > minimum else 0
        knob_x = int(TRACK_X1 + ratio*(TRACK_X2-TRACK_X1))
        pygame.draw.line(screen, (85, 155, 190), (TRACK_X1, y+27), (knob_x, y+27), 5)
        pygame.draw.circle(screen, WHITE, (knob_x, y+27), 7)
    label(screen, "白色外环 = 出生时发生变异", 780, 690, small, (190, 220, 255))
    label(screen, "变异只在繁殖产生后代时判定", 780, 713, small, MUTED)
    pygame.draw.rect(screen, (55, 105, 145), (780, 740, 140, 30), border_radius=5)
    label(screen, "继续" if paused else "暂停", 830, 745, small)
    pygame.draw.rect(screen, (85, 85, 95), (935, 740, 140, 30), border_radius=5)
    label(screen, "应用并重置", 965, 745, small)
    label(screen, f"速度 {speed}x | 空格暂停 | +/- 调速 | S 导出CSV", 28, 795, small, MUTED)
    label(screen, "图例： ●迅捷型   ▲耐受型   ■捕食者   ·植物", 620, 795, small, MUTED)
