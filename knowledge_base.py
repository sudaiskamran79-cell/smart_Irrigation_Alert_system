"""
knowledge_base.py - everything the system knows about irrigation.

Moisture is expressed as % of available water: 0 = wilting point, 100 = field capacity.
Crop trigger = 100 x (1 - p), with p = depletion fraction from FAO-56, Table 22.
Values marked DESIGN are project settings that a local expert should adjust.
"""
from engine import Rule

# crop label in the dataset -> p. Crops that were not matched to a Table 22 row use 0.50.
FAO_P = {"rice": 0.20, "maize": 0.55, "chickpea": 0.50, "kidneybeans": 0.45,
         "mungbean": 0.45, "lentil": 0.50, "banana": 0.35, "grapes": 0.35,
         "watermelon": 0.40, "muskmelon": 0.40, "apple": 0.50, "orange": 0.50,
         "coconut": 0.65, "cotton": 0.65, "coffee": 0.40}
DEFAULT_P = 0.50
CRITICAL_SHARE = 0.60        # DESIGN: critical level = 60 % of the trigger level


def crop_profile(crop):
    p = FAO_P.get(crop, DEFAULT_P)
    trigger = round(100 * (1 - p), 1)
    return {"threshold": trigger, "critical": round(trigger * CRITICAL_SHARE, 1),
            "profile": "FAO-56" if crop in FAO_P else "default"}


def prepare(reading):
    """Turn one raw sensor reading into the initial facts of the engine."""
    facts = {k: v for k, v in reading.items() if v is not None}
    facts.update(crop_profile(facts.get("crop")))
    a, b = facts.get("soil_moisture"), facts.get("soil_moisture_2")
    if a is not None and b is not None:
        facts["probe_gap"] = round(abs(a - b), 1)
    return facts


ACTIVE = ("URGENT", "HIGH", "NORMAL")
BAD = ("MISSING", "FAULTY")

RULES = [
    # ---- A. Data quality: can the soil readings be trusted? ----
    Rule("R01", "Data quality", 95, (("soil_moisture", "unknown", None),), ("main_probe", "MISSING"), "the main soil probe sent no reading"),
    Rule("R02", "Data quality", 95, (("soil_moisture", "outside", (0, 100)),), ("main_probe", "FAULTY"), "the main probe reading is physically impossible"),
    Rule("R03", "Data quality", 95, (("soil_moisture", "between", (0, 100)),), ("main_probe", "OK"), "the main probe reading is in the valid range"),
    Rule("R04", "Data quality", 95, (("soil_moisture_2", "unknown", None),), ("backup_probe", "MISSING"), "the backup soil probe sent no reading"),
    Rule("R05", "Data quality", 95, (("soil_moisture_2", "outside", (0, 100)),), ("backup_probe", "FAULTY"), "the backup probe reading is physically impossible"),
    Rule("R06", "Data quality", 95, (("soil_moisture_2", "between", (0, 100)),), ("backup_probe", "OK"), "the backup probe reading is in the valid range"),
    Rule("R07", "Data quality", 93, (("main_probe", "==", "OK"), ("backup_probe", "==", "OK"), ("probe_gap", ">", 25)), ("reading_quality", "CONFLICT"), "the two probes disagree by more than 25 points"),
    Rule("R08", "Data quality", 92, (("main_probe", "==", "OK"),), ("reading_quality", "GOOD"), "the main probe can be used"),
    Rule("R09", "Data quality", 92, (("main_probe", "in", BAD), ("backup_probe", "==", "OK")), ("reading_quality", "BACKUP"), "the backup probe replaces the main probe"),
    Rule("R10", "Data quality", 92, (("main_probe", "in", BAD), ("backup_probe", "in", BAD)), ("reading_quality", "NONE"), "no soil probe can be used"),
    Rule("R11", "Data quality", 90, (("reading_quality", "==", "GOOD"),), ("moisture", "@soil_moisture"), "moisture is taken from the main probe"),
    Rule("R12", "Data quality", 90, (("reading_quality", "==", "BACKUP"),), ("moisture", "@soil_moisture_2"), "moisture is taken from the backup probe"),

    # ---- B. Soil state ----
    Rule("R13", "Soil state", 84, (("moisture", "<", "@critical"),), ("soil_state", "CRITICAL"), "moisture is below the critical level of this crop"),
    Rule("R14", "Soil state", 82, (("moisture", "<", "@threshold"),), ("soil_state", "DRY"), "moisture is below the trigger level of this crop"),
    Rule("R15", "Soil state", 84, (("moisture", ">=", 90),), ("soil_state", "WET"), "the soil is close to field capacity"),
    Rule("R16", "Soil state", 80, (("moisture", ">=", "@threshold"),), ("soil_state", "ADEQUATE"), "moisture is above the trigger level of this crop"),

    # ---- C. Weather ----
    Rule("R17", "Weather", 76, (("temperature", ">=", 32), ("humidity", "<", 50)), ("water_demand", "HIGH"), "hot and dry air increases crop water use"),
    Rule("R18", "Weather", 76, (("temperature", ">=", 38),), ("water_demand", "HIGH"), "extreme heat increases crop water use"),
    Rule("R19", "Weather", 74, (("temperature", "<", 18),), ("water_demand", "LOW"), "cool weather reduces crop water use"),
    Rule("R20", "Weather", 70, (("temperature", "known", None),), ("water_demand", "MODERATE"), "no extreme weather condition applies"),
    Rule("R21", "Weather", 76, (("raining_now", "==", True),), ("rain_outlook", "RAINING"), "it is raining now"),
    Rule("R22", "Weather", 74, (("rain_forecast", ">=", 10),), ("rain_outlook", "EXPECTED"), "at least 10 mm of rain is forecast in 24 hours"),
    Rule("R23", "Weather", 72, (("rain_forecast", "<", 10),), ("rain_outlook", "DRY"), "no useful rain is forecast"),
    Rule("R24", "Weather", 72, (("rain_forecast", "unknown", None),), ("rain_outlook", "NO_DATA"), "the rain forecast is not available"),

    # ---- D. Water tank ----
    Rule("R25", "Water tank", 67, (("tank_level", "unknown", None),), ("water_status", "UNKNOWN"), "the tank sensor sent no reading"),
    Rule("R26", "Water tank", 67, (("tank_level", "outside", (0, 100)),), ("water_status", "UNKNOWN"), "the tank reading is physically impossible"),
    Rule("R27", "Water tank", 66, (("tank_level", "<", 10),), ("water_status", "EMPTY"), "the tank is below 10 %, the pump could run dry"),
    Rule("R28", "Water tank", 64, (("tank_level", "<", 30),), ("water_status", "LOW"), "the tank is below 30 %"),
    Rule("R29", "Water tank", 62, (("tank_level", ">=", 30),), ("water_status", "SUFFICIENT"), "the tank holds enough water"),

    # ---- E. Irrigation need ----
    Rule("R30", "Need", 58, (("soil_state", "==", "CRITICAL"),), ("need", "URGENT"), "the crop is under severe water stress"),
    Rule("R31", "Need", 56, (("soil_state", "==", "DRY"), ("water_demand", "==", "HIGH")), ("need", "HIGH"), "dry soil and high water demand act together"),
    Rule("R32", "Need", 54, (("soil_state", "==", "DRY"),), ("need", "NORMAL"), "the soil has dried to the trigger level"),
    Rule("R33", "Need", 54, (("soil_state", "in", ("ADEQUATE", "WET")),), ("need", "NONE"), "the soil still holds enough water"),

    # ---- F. Decision (a higher priority is an exception to the rules below it) ----
    Rule("R34", "Decision", 48, (("reading_quality", "in", ("CONFLICT", "NONE")),), ("decision", "CHECK_SENSORS"), "the soil readings cannot be trusted"),
    Rule("R35", "Decision", 46, (("need", "in", ACTIVE), ("water_status", "==", "EMPTY")), ("decision", "WATER_SHORTAGE"), "the crop needs water but the tank is empty"),
    Rule("R36", "Decision", 44, (("need", "in", ACTIVE), ("rain_outlook", "==", "RAINING")), ("decision", "HOLD_RAIN"), "rain is already supplying water"),
    Rule("R37", "Decision", 42, (("need", "==", "URGENT"), ("water_status", "in", ("SUFFICIENT", "LOW"))), ("decision", "IRRIGATE_NOW"), "the crop cannot wait"),
    Rule("R38", "Decision", 40, (("need", "in", ("HIGH", "NORMAL")), ("rain_outlook", "==", "EXPECTED")), ("decision", "DELAY_RAIN"), "expected rain can cover the need"),
    Rule("R39", "Decision", 38, (("need", "in", ("HIGH", "NORMAL")), ("wind_speed", ">=", 25)), ("decision", "DELAY_WIND"), "strong wind would blow the spray away"),
    Rule("R40", "Decision", 36, (("need", "in", ACTIVE), ("water_status", "==", "UNKNOWN")), ("decision", "CHECK_TANK"), "the pump must not start without a tank reading"),
    Rule("R41", "Decision", 34, (("need", "in", ("HIGH", "NORMAL")), ("water_status", "in", ("SUFFICIENT", "LOW"))), ("decision", "IRRIGATE"), "the soil is dry and water is available"),
    Rule("R42", "Decision", 30, (("need", "==", "NONE"),), ("decision", "NO_IRRIGATION"), "no water is needed"),

    # ---- G. Dose and alert colour ----
    Rule("R43", "Output", 26, (("decision", "in", ("IRRIGATE_NOW", "IRRIGATE")), ("water_status", "==", "LOW")), ("dose", "REDUCED"), "water must be saved because the tank is low"),
    Rule("R44", "Output", 26, (("decision", "==", "IRRIGATE_NOW"), ("rain_outlook", "==", "EXPECTED")), ("dose", "REDUCED"), "expected rain will supply the rest"),
    Rule("R45", "Output", 24, (("decision", "in", ("IRRIGATE_NOW", "IRRIGATE")),), ("dose", "FULL"), "nothing limits the irrigation"),
    Rule("R46", "Output", 20, (("decision", "in", ("IRRIGATE_NOW", "WATER_SHORTAGE")),), ("alert", "RED"), "immediate action is required"),
    Rule("R47", "Output", 20, (("decision", "in", ("IRRIGATE", "CHECK_SENSORS", "CHECK_TANK")),), ("alert", "ORANGE"), "action is required today"),
    Rule("R48", "Output", 20, (("decision", "in", ("HOLD_RAIN", "DELAY_RAIN", "DELAY_WIND")),), ("alert", "YELLOW"), "wait and check again later"),
    Rule("R49", "Output", 20, (("decision", "==", "NO_IRRIGATION"),), ("alert", "GREEN"), "no action is required"),
]


def check_rules(rules=RULES):
    """Static checks: unique ids, and 'unknown' used only on raw inputs."""
    ids = [r.id for r in rules]
    assert len(ids) == len(set(ids)), "duplicate rule id"
    derived = {r.conclusion[0] for r in rules}
    for r in rules:
        for slot, op, _ in r.conditions:
            assert not (op == "unknown" and slot in derived), f"{r.id}: unsafe negation"
    return True
