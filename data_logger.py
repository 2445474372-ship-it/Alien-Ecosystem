import csv
from pathlib import Path

# 相对项目目录定位，从别的目录启动时也导出到同一位置。
DEFAULT_CSV = Path(__file__).resolve().parent / "data" / "simulation.csv"

class DataLogger:
    def __init__(self):
        self.rows = []

    def record(self, tick, counts, mean_tolerance, plants):
        self.rows.append({
            "tick": tick,
            "swift": counts.get("swift", 0),
            "tolerant": counts.get("tolerant", 0),
            "predator": counts.get("predator", 0),
            "total_animals": sum(counts.values()),
            "plants": plants,
            "mean_tolerance": round(mean_tolerance, 2),
        })

    def export_csv(self, path=DEFAULT_CSV):
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        fields = ["tick", "swift", "tolerant", "predator",
                  "total_animals", "plants", "mean_tolerance"]
        with target.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(self.rows)
        return target
