import random
import math
from collections import Counter
from organisms import Organism
from environment import Environment
from data_logger import DataLogger

MOVEMENT_SCALE = 0.5  # V8：所有生物的实际移动距离统一降低到 V7 的一半

SPECIES = {
    "swift": {"speed": 78, "tolerance": 48, "fertility": 48, "energy": 120},
    "tolerant": {"speed": 43, "tolerance": 86, "fertility": 58, "energy": 120},
    "predator": {"speed": 82, "tolerance": 55, "fertility": 38, "energy": 135},
}

class Ecosystem:
    def __init__(self, seed=None, params=None):
        if seed is not None:
            random.seed(seed)
        self.params = dict(params or {})
        self.width, self.height = 50, 50
        self.environment = Environment(self.width, self.height,
            plant_count=int(self.params.get("plants", 260)),
            regrow_chance=float(self.params.get("regrow", 10)) / 100)
        self.environment.change_conditions(
            temperature=self.params.get("temperature", 25),
            water=self.params.get("water", 70))
        self.organisms = []
        self.tick = 0
        self.logger = DataLogger()
        self.mutation_births_total = 0
        counts = [int(self.params.get(k, d)) for k, d in (("swift", 4), ("tolerant", 3), ("predator", 3))]
        for species, count in zip(("swift", "tolerant", "predator"), counts):
            p = SPECIES[species]
            for _ in range(max(0, count)):
                self.organisms.append(Organism(species, random.randrange(self.width), random.randrange(self.height),
                    p["energy"], p["speed"], p["tolerance"], p["fertility"]))
        self._record()

    def counts(self):
        c = Counter(o.species for o in self.organisms)
        return {k: c.get(k, 0) for k in SPECIES}

    def _delta(self, from_x, from_y, to_x, to_y):
        """从起点指向终点的最短位移。地图左右、上下相连，跨边界可能更近。"""
        dx = (to_x - from_x + self.width / 2) % self.width - self.width / 2
        dy = (to_y - from_y + self.height / 2) % self.height - self.height / 2
        return dx, dy

    def _distance(self, a, b):
        return math.hypot(*self._delta(a.x, a.y, b[0], b[1]))

    def _nearest_plant(self, organism, radius=7):
        # 每 tick 每只草食生物都要扫描全部植物，是最耗时的部分，因此展开计算并提前跳过远处植物。
        x, y, width, height = organism.x, organism.y, self.width, self.height
        half_w, half_h = width / 2, height / 2
        nearest, best = None, radius
        for plant in self.environment.plants:
            dx = abs(x - plant[0])
            if dx > half_w: dx = width - dx
            if dx > best: continue
            dy = abs(y - plant[1])
            if dy > half_h: dy = height - dy
            if dy > best: continue
            distance = math.hypot(dx, dy)
            if distance < best or (nearest is None and distance <= best):
                nearest, best = plant, distance
        return nearest

    def _nearest_prey(self, predator, dead_ids, radius=10):
        prey = [o for o in self.organisms if id(o) not in dead_ids and o is not predator
                and o.species in ("swift", "tolerant")
                and self._distance(predator, (o.x, o.y)) <= radius]
        return min(prey, key=lambda o: self._distance(predator, (o.x, o.y))) if prey else None

    def _steer_toward(self, organism, desired_angle, max_turn=0.20):
        """平滑转向：每个 tick 只允许小幅改变朝向。"""
        difference = (desired_angle - organism.heading + math.pi) % math.tau - math.pi
        difference = max(-max_turn, min(max_turn, difference))
        organism.heading = (organism.heading + difference) % math.tau

    def _move_toward(self, organism, target):
        dx, dy = self._delta(organism.x, organism.y, target[0], target[1])
        distance = math.hypot(dx, dy)
        if distance > 0:
            self._steer_toward(organism, math.atan2(dy, dx), max_turn=0.24)
            step = (0.10 + organism.speed / 100 * 0.45) * MOVEMENT_SCALE
            organism.x = (organism.x + math.cos(organism.heading) * step) % self.width
            organism.y = (organism.y + math.sin(organism.heading) * step) % self.height

    def _random_move(self, organism):
        # 保留上一 tick 的方向，只做轻微转向，形成连续、平滑的游动轨迹。
        organism.heading = (organism.heading + random.uniform(-0.18, 0.18)) % math.tau
        step = (0.10 + organism.speed / 100 * 0.45) * MOVEMENT_SCALE
        organism.x = (organism.x + math.cos(organism.heading) * step) % self.width
        organism.y = (organism.y + math.sin(organism.heading) * step) % self.height

    def _environment_stress(self, organism):
        """每 tick 的环境额外能量损耗；温度和缺水都会产生可观察影响。"""
        # 25°C 是当前模型设定的参考温度。耐受力越高，受到的压力越小。
        susceptibility = 1.0 - max(0.0, min(100.0, organism.tolerance)) / 120.0
        temperature_deviation = abs(self.environment.temperature - 25.0)
        temperature_cost = temperature_deviation * 0.012 * susceptibility

        # 水资源低于 60% 后开始产生缺水压力，严重缺水时损耗明显增加。
        water_deficit = max(0.0, 60.0 - self.environment.water)
        water_cost = water_deficit * 0.012 * susceptibility
        return temperature_cost + water_cost

    def _reproduce(self, parent, newborns):
        if parent.energy < 145 or parent.cooldown > 0:
            return
        chance = 0.003 + parent.fertility / 100 * 0.009
        if random.random() < chance:
            traits = parent.mutate(float(self.params.get("mutation", 12)))
            changed = any(abs(traits[k] - getattr(parent, k)) > 1e-9
                          for k in ("speed", "tolerance", "fertility"))
            if changed:
                self.mutation_births_total += 1
            child_energy = 48
            parent.energy -= child_energy
            newborns.append(Organism(parent.species, parent.x, parent.y, child_energy,
                traits["speed"], traits["tolerance"], traits["fertility"],
                generation=parent.generation + 1, cooldown=70, mutated=changed,
                heading=parent.heading))
            parent.cooldown = 90

    def step(self):
        self.tick += 1
        self.environment.regrow()
        newborns, dead_ids = [], set()
        random.shuffle(self.organisms)
        for organism in list(self.organisms):
            if id(organism) in dead_ids:
                continue
            organism.age += 1
            organism.cooldown = max(0, organism.cooldown - 1)
            organism.hunt_cooldown = max(0, organism.hunt_cooldown - 1)
            if organism.is_predator:
                prey = self._nearest_prey(organism, dead_ids)
                if prey:
                    distance = self._distance(organism, (prey.x, prey.y))
                    if distance < 1.6 and organism.hunt_cooldown == 0 and random.random() < (0.38 if prey.species == "swift" else 0.22):
                        organism.energy = min(190, organism.energy + 68)
                        dead_ids.add(id(prey))
                        organism.hunt_cooldown = 45
                    else:
                        self._move_toward(organism, (prey.x, prey.y))
                else:
                    self._random_move(organism)
                organism.energy -= 0.13
            else:
                # 先检查捕食者；即使附近没有植物，也会优先逃跑。
                hunters = [p for p in self.organisms if p.species == "predator"
                           and id(p) not in dead_ids
                           and self._distance(organism, (p.x, p.y)) < 6]
                if hunters:
                    hunter = min(hunters, key=lambda p: self._distance(organism, (p.x, p.y)))
                    dx, dy = self._delta(hunter.x, hunter.y, organism.x, organism.y)
                    escape_speed = (0.58 if organism.species == "swift" else 0.72) * MOVEMENT_SCALE
                    self._steer_toward(organism, math.atan2(dy, dx), max_turn=0.38)
                    organism.x = (organism.x + math.cos(organism.heading)*escape_speed) % self.width
                    organism.y = (organism.y + math.sin(organism.heading)*escape_speed) % self.height
                else:
                    plant = self._nearest_plant(organism, radius=11 if organism.species == "tolerant" else 8)
                    if plant:
                        distance = self._distance(organism, plant)
                        if distance < 0.8:
                            self.environment.plants.discard(plant)
                            organism.energy = min(170, organism.energy + 28)
                        else:
                            self._move_toward(organism, plant)
                    else:
                        self._random_move(organism)
                # 迅捷型速度快但消耗略高；耐受型行动慢、代谢更低。
                organism.energy -= 0.28 if organism.species == "swift" else 0.10
            organism.energy -= self._environment_stress(organism)
            if organism.age > 4000 or organism.energy <= 0:
                dead_ids.add(id(organism))
            else:
                self._reproduce(organism, newborns)
        self.organisms = [o for o in self.organisms if id(o) not in dead_ids]
        if len(self.organisms) + len(newborns) > 220:
            newborns = newborns[:max(0, 220-len(self.organisms))]
        self.organisms.extend(newborns)
        self.environment.water = max(0, min(100, self.environment.water + random.uniform(-0.08, 0.08)))
        if self.tick % 10 == 0:
            self._record()

    def _record(self):
        counts = self.counts()
        tolerances = [o.tolerance for o in self.organisms]
        mean_tol = sum(tolerances) / len(tolerances) if tolerances else 0
        self.logger.record(self.tick, counts, mean_tol, len(self.environment.plants))
