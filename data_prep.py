"""
data_prep.py - build field scenarios from the Kaggle Crop Recommendation Dataset.

FROM THE DATASET : crop label, temperature, humidity
SIMULATED        : soil moisture (2 probes), tank level, rain forecast, rain now, wind speed
The random seed is fixed, so the same scenarios are produced every time.
"""
import csv
import random

SOURCE = "data/Crop_recommendation.csv"
TARGET = "data/scenarios.csv"
SEED = 16024
FIELDS = ["crop", "soil_moisture", "soil_moisture_2", "temperature", "humidity",
          "rain_forecast", "raining_now", "tank_level", "wind_speed"]


def build():
    rnd = random.Random(SEED)
    out = []
    with open(SOURCE, newline="") as f:
        for row in csv.DictReader(f):
            true = rnd.uniform(5, 100)                                # real soil moisture
            main = min(100, max(0, true + rnd.gauss(0, 2)))
            back = min(100, max(0, true + rnd.gauss(0, 4)))
            u = rnd.random()
            if u < 0.05:
                main = None                                           # lost reading
            elif u < 0.08:
                main = rnd.choice([-20, 140, 255])                    # impossible reading
            elif u < 0.11:
                main = (true + 50) % 100                              # stuck / drifting probe
            if rnd.random() < 0.10:
                back = None
            rain = 0 if rnd.random() < 0.7 else rnd.uniform(1, 40)
            out.append({
                "crop": row["label"],
                "soil_moisture": main if main is None else round(main, 1),
                "soil_moisture_2": back if back is None else round(back, 1),
                "temperature": round(float(row["temperature"]), 1),
                "humidity": round(float(row["humidity"]), 1),
                "rain_forecast": None if rnd.random() < 0.06 else round(rain, 1),
                "raining_now": rnd.random() < 0.08,
                "tank_level": None if rnd.random() < 0.04 else round(rnd.uniform(0, 100), 1),
                "wind_speed": round(rnd.uniform(0, 35), 1)})
    with open(TARGET, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(out)
    return out


def load():
    """Read scenarios.csv back; empty cells become None (unknown)."""
    rows = []
    with open(TARGET, newline="") as f:
        for r in csv.DictReader(f):
            rows.append({k: (None if v == "" else v if k == "crop" else v == "True"
                             if k == "raining_now" else float(v)) for k, v in r.items()})
    return rows


if __name__ == "__main__":
    print(len(build()), "scenarios written to", TARGET)
