"""data.py - 2,200 farm situations.

From the Kaggle dataset: crop and temperature.
Simulated: soil moisture, rain forecast and tank level (about 5 % of each is missing).
"""
import csv
import os
import random

FOLDER = os.path.dirname(os.path.abspath(__file__))


def load_situations():
    random.seed(16024)                       # the same numbers in every run

    def sensor(value):
        return None if random.random() < 0.05 else round(value)

    situations = []
    with open(os.path.join(FOLDER, "data", "Crop_recommendation.csv")) as file:
        for row in csv.DictReader(file):
            rain = random.uniform(0, 40) if random.random() < 0.3 else 0
            situations.append({"crop": row["label"],
                               "temperature": round(float(row["temperature"]), 1),
                               "soil_moisture": sensor(random.uniform(0, 100)),
                               "rain_forecast": sensor(rain),
                               "tank_level": sensor(random.uniform(0, 100))})
    return situations
