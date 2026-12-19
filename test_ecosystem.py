"""自动化测试：覆盖生态模型、环境、遗传和数据导出等核心行为。"""
import csv
import tempfile
import unittest
from pathlib import Path

from ecosystem import Ecosystem
from environment import Environment
from organisms import Organism


class MutationTests(unittest.TestCase):
    def test_mutated_traits_stay_within_allowed_range(self):
        parent = Organism("swift", 1, 1, 120, 78, 48, 48)
        for _ in range(200):
            child = parent.mutate(100)
            for trait in ("speed", "tolerance", "fertility"):
                self.assertGreaterEqual(child[trait], 5)
                self.assertLessEqual(child[trait], 100)

    def test_zero_mutation_probability_preserves_traits(self):
        parent = Organism("swift", 1, 1, 120, 78, 48, 48)
        child = parent.mutate(0)
        self.assertEqual(child, {"speed": 78, "tolerance": 48, "fertility": 48})


class EnvironmentTests(unittest.TestCase):
    def test_initial_plant_count_and_capacity(self):
        env = Environment(50, 50, plant_count=80, regrow_chance=0)
        self.assertEqual(len(env.plants), 80)
        self.assertLessEqual(len(env.plants), env.plant_capacity)

    def test_environment_conditions_are_clamped(self):
        env = Environment()
        env.change_conditions(temperature=100, water=-10)
        self.assertEqual(env.temperature, 60)
        self.assertEqual(env.water, 0)
        env.change_conditions(temperature=-100, water=150)
        self.assertEqual(env.temperature, -20)
        self.assertEqual(env.water, 100)

    def test_no_plant_regrowth_when_probability_is_zero(self):
        env = Environment(plant_count=20, regrow_chance=0)
        before = set(env.plants)
        for _ in range(20):
            env.regrow()
        self.assertEqual(env.plants, before)


class EcosystemTests(unittest.TestCase):
    def test_default_initial_population_is_ten(self):
        eco = Ecosystem(seed=1)
        self.assertEqual(eco.counts(), {"swift": 4, "tolerant": 3, "predator": 3})
        self.assertEqual(sum(eco.counts().values()), 10)

    def test_zero_population_is_supported(self):
        eco = Ecosystem(seed=1, params={"swift": 0, "tolerant": 0, "predator": 0})
        self.assertEqual(sum(eco.counts().values()), 0)
        eco.step()
        self.assertEqual(sum(eco.counts().values()), 0)

    def test_population_parameters_are_applied(self):
        eco = Ecosystem(seed=2, params={"swift": 2, "tolerant": 5, "predator": 1})
        self.assertEqual(eco.counts(), {"swift": 2, "tolerant": 5, "predator": 1})

    def test_environment_stress_increases_in_extreme_conditions(self):
        eco = Ecosystem(seed=3)
        organism = eco.organisms[0]
        eco.environment.change_conditions(temperature=25, water=70)
        normal = eco._environment_stress(organism)
        eco.environment.change_conditions(temperature=60, water=0)
        extreme = eco._environment_stress(organism)
        self.assertGreater(extreme, normal)

    def test_step_advances_and_records_every_ten_ticks(self):
        eco = Ecosystem(seed=4)
        initial_rows = len(eco.logger.rows)
        for _ in range(9):
            eco.step()
        self.assertEqual(eco.tick, 9)
        self.assertEqual(len(eco.logger.rows), initial_rows)
        eco.step()
        self.assertEqual(eco.tick, 10)
        self.assertEqual(len(eco.logger.rows), initial_rows + 1)
        self.assertEqual(eco.logger.rows[-1]["tick"], 10)

    def test_simulation_runs_for_multiple_seeds(self):
        for seed in range(5):
            with self.subTest(seed=seed):
                eco = Ecosystem(seed=seed)
                for _ in range(300):
                    eco.step()
                self.assertEqual(eco.tick, 300)
                self.assertLessEqual(sum(eco.counts().values()), 220)
                self.assertLessEqual(len(eco.environment.plants), eco.environment.plant_capacity)

    def test_csv_export_contains_header_and_data_rows(self):
        eco = Ecosystem(seed=5)
        for _ in range(10):
            eco.step()
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "nested" / "simulation.csv"
            returned_path = eco.logger.export_csv(output)
            self.assertTrue(returned_path.exists())
            with returned_path.open("r", encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 2)  # 初始记录 + 第10 tick记录
            self.assertEqual(rows[-1]["tick"], "10")
            self.assertIn("total_animals", rows[-1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
