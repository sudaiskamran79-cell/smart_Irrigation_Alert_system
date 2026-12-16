"""test_cases.py - 16 hand-written scenarios with the expected decision, dose and alert."""

BASE = dict(crop="maize", soil_moisture=35, soil_moisture_2=37, temperature=27, humidity=60,
            rain_forecast=0, raining_now=False, tank_level=80, wind_speed=8)


def case(**changes):
    return {**BASE, **changes}


# (id, description, reading, expected decision, expected dose, expected alert)
CASES = [
    ("T01", "Dry soil, normal weather", case(), "IRRIGATE", "FULL", "ORANGE"),
    ("T02", "Moist soil", case(soil_moisture=70, soil_moisture_2=72), "NO_IRRIGATION", None, "GREEN"),
    ("T03", "Critically dry soil", case(soil_moisture=15, soil_moisture_2=18), "IRRIGATE_NOW", "FULL", "RED"),
    ("T04", "Dry soil, rain forecast", case(rain_forecast=18), "DELAY_RAIN", None, "YELLOW"),
    ("T05", "Critical soil, rain forecast (exception)", case(soil_moisture=15, soil_moisture_2=18, rain_forecast=18), "IRRIGATE_NOW", "REDUCED", "RED"),
    ("T06", "Dry soil, raining now", case(raining_now=True), "HOLD_RAIN", None, "YELLOW"),
    ("T07", "Critical soil, empty tank", case(soil_moisture=15, soil_moisture_2=18, tank_level=4), "WATER_SHORTAGE", None, "RED"),
    ("T08", "Dry soil, low tank", case(tank_level=20), "IRRIGATE", "REDUCED", "ORANGE"),
    ("T09", "Dry soil, strong wind", case(wind_speed=32), "DELAY_WIND", None, "YELLOW"),
    ("T10", "Main probe missing, backup works", case(soil_moisture=None), "IRRIGATE", "FULL", "ORANGE"),
    ("T11", "Main probe impossible (140), backup moist", case(soil_moisture=140, soil_moisture_2=75), "NO_IRRIGATION", None, "GREEN"),
    ("T12", "Both probes missing", case(soil_moisture=None, soil_moisture_2=None), "CHECK_SENSORS", None, "ORANGE"),
    ("T13", "Probes contradict each other", case(soil_moisture=20, soil_moisture_2=80), "CHECK_SENSORS", None, "ORANGE"),
    ("T14", "Tank sensor missing", case(tank_level=None), "CHECK_TANK", None, "ORANGE"),
    ("T15", "Same moisture, different crop (rice, 60 %)", case(crop="rice", soil_moisture=60, soil_moisture_2=62), "IRRIGATE", "FULL", "ORANGE"),
    ("T16", "All weather data missing", case(temperature=None, humidity=None, rain_forecast=None, raining_now=None, wind_speed=None), "IRRIGATE", "FULL", "ORANGE"),
]
