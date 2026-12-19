from dataclasses import dataclass
import random

@dataclass(eq=False)
class Organism:
    species: str
    x: float
    y: float
    energy: float
    speed: float
    tolerance: float
    fertility: float
    age: int = 0
    generation: int = 0
    cooldown: int = 0
    hunt_cooldown: int = 0
    mutated: bool = False  # 是否在出生时发生过变异，用于可视化
    heading: float = 0.0  # 当前移动方向，避免每帧随机改变方向造成抖动

    @property
    def is_predator(self):
        return self.species == "predator"

    def mutate(self, mutation_percent=12):
        """后代继承亲代性状，按用户设置的概率发生可观察的性状变异。"""
        child = {}
        for key in ("speed", "tolerance", "fertility"):
            value = getattr(self, key)
            if random.random() < max(0, min(100, mutation_percent)) / 100:
                value += random.uniform(-8, 8)
            child[key] = max(5, min(100, value))
        return child
