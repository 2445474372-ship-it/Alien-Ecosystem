import random

class Environment:
    def __init__(self, width=50, height=50, plant_count=190, regrow_chance=0.06):
        self.width, self.height = width, height
        self.temperature, self.water = 25.0, 70.0
        self.plants = set()
        self.plant_capacity = 500
        self.regrow_chance = max(0.0, min(0.2, regrow_chance))
        attempts = 0
        while len(self.plants) < max(0, min(plant_count, self.plant_capacity)) and attempts < plant_count * 5 + 10:
            self.plants.add((random.randrange(width), random.randrange(height)))
            attempts += 1

    def regrow(self):
        """植物再生同时受水资源和温度影响。"""
        if len(self.plants) >= self.plant_capacity:
            return

        # 水资源越充足，再生越快；极端温度也会抑制植物生长。
        water_factor = 0.15 + 0.85 * (self.water / 100.0)
        temperature_deviation = abs(self.temperature - 25.0)
        temperature_factor = max(0.15, 1.0 - temperature_deviation / 50.0)
        chance = self.regrow_chance * water_factor * temperature_factor

        for _ in range(5):
            if len(self.plants) >= self.plant_capacity:
                break
            if random.random() < chance:
                self.plants.add((random.randrange(self.width), random.randrange(self.height)))

    def change_conditions(self, temperature=None, water=None):
        if temperature is not None:
            self.temperature = max(-20, min(60, float(temperature)))
        if water is not None:
            self.water = max(0, min(100, float(water)))
