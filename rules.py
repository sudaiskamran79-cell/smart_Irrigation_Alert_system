"""rules.py - the irrigation knowledge: crop groups, valid ranges and 21 rules."""

# The soil level at which watering should start depends on the crop.
THIRSTY = ["rice", "banana", "grapes", "watermelon", "muskmelon", "coffee"]    # below 60 %
HARDY = ["cotton", "coconut"]                                                  # below 35 %
# All other crops are NORMAL                                                   # below 50 %

VALID = {"soil_moisture": (0, 100), "temperature": (-10, 60),
         "rain_forecast": (0, 500), "tank_level": (0, 100)}


def prepare(reading):
    """Turn one sensor reading into facts. Impossible values count as missing."""
    facts = {}
    for name, (low, high) in VALID.items():
        value = reading.get(name)
        if value is not None and low <= value <= high:
            facts[name] = value
    crop = reading.get("crop")
    facts["crop_group"] = ("THIRSTY" if crop in THIRSTY else
                           "HARDY" if crop in HARDY else "NORMAL")
    return facts


def rule(id, priority, conditions, conclusion, reason):
    return {"id": id, "priority": priority, "if": conditions, "then": conclusion, "why": reason}


RULES = [
    # A. How dry is the soil?
    rule("R1", 40, [("soil_moisture", "is missing", None)], ("soil", "UNKNOWN"), "the soil sensor gives no usable reading"),
    rule("R2", 39, [("soil_moisture", "below", 20)], ("soil", "VERY_DRY"), "soil moisture is below 20 %"),
    rule("R3", 38, [("crop_group", "is", "THIRSTY"), ("soil_moisture", "below", 60)], ("soil", "DRY"), "a thirsty crop needs at least 60 % moisture"),
    rule("R4", 38, [("crop_group", "is", "NORMAL"), ("soil_moisture", "below", 50)], ("soil", "DRY"), "a normal crop needs at least 50 % moisture"),
    rule("R5", 38, [("crop_group", "is", "HARDY"), ("soil_moisture", "below", 35)], ("soil", "DRY"), "a hardy crop needs at least 35 % moisture"),
    rule("R6", 37, [("soil_moisture", "at least", 20)], ("soil", "MOIST"), "the soil has enough water for this crop"),

    # B. Is rain coming, and is there water in the tank?
    rule("R7", 36, [("rain_forecast", "at least", 10)], ("rain", "EXPECTED"), "10 mm of rain or more is expected in 24 hours"),
    rule("R8", 35, [("tank_level", "is missing", None)], ("tank", "UNKNOWN"), "the tank sensor gives no usable reading"),
    rule("R9", 34, [("tank_level", "below", 10)], ("tank", "EMPTY"), "the tank is below 10 %"),
    rule("R10", 33, [("tank_level", "at least", 10)], ("tank", "OK"), "there is water in the tank"),

    # C. How much does the crop need water?
    rule("R11", 29, [("soil", "is", "VERY_DRY")], ("need", "URGENT"), "very dry soil harms the crop quickly"),
    rule("R12", 28, [("soil", "is", "DRY"), ("temperature", "at least", 35)], ("need", "URGENT"), "dry soil and great heat act together"),
    rule("R13", 27, [("soil", "is", "DRY")], ("need", "NORMAL"), "the soil is dry"),
    rule("R14", 26, [("soil", "is", "MOIST")], ("need", "NONE"), "the soil is moist"),

    # D. What should the farmer do?
    rule("R15", 17, [("soil", "is", "UNKNOWN")], ("decision", "CHECK SENSOR"), "we cannot decide without a soil reading"),
    rule("R16", 16, [("need", "is not", "NONE"), ("tank", "is", "EMPTY")], ("decision", "REFILL TANK"), "the crop needs water but the tank is empty"),
    rule("R17", 15, [("need", "is not", "NONE"), ("tank", "is", "UNKNOWN")], ("decision", "CHECK TANK"), "the pump must not start if the tank may be empty"),
    rule("R18", 14, [("need", "is", "URGENT"), ("tank", "is", "OK")], ("decision", "IRRIGATE NOW"), "the crop cannot wait"),
    rule("R19", 13, [("need", "is", "NORMAL"), ("rain", "is", "EXPECTED")], ("decision", "WAIT FOR RAIN"), "the rain can water the field"),
    rule("R20", 12, [("need", "is", "NORMAL"), ("tank", "is", "OK")], ("decision", "IRRIGATE TODAY"), "the soil is dry and water is available"),
    rule("R21", 11, [("need", "is", "NONE")], ("decision", "DO NOT IRRIGATE"), "the crop does not need water"),
]

COLOUR = {"IRRIGATE NOW": "RED", "REFILL TANK": "RED",
          "IRRIGATE TODAY": "ORANGE", "CHECK SENSOR": "ORANGE", "CHECK TANK": "ORANGE",
          "WAIT FOR RAIN": "YELLOW", "DO NOT IRRIGATE": "GREEN"}
