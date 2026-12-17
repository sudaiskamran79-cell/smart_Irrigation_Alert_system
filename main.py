"""main.py - run the project in the console.

python main.py            one example with the full explanation
python main.py T5         another example (T1 to T14)
python main.py test       all 14 test cases
python main.py loop       loop-prevention test
python main.py compare    2,200 situations: results and forward/backward comparison
"""
import sys
from collections import Counter

import engine
from data import load_situations
from engine import backward, forward, why_not
from rules import COLOUR, RULES, prepare


def reading(crop="maize", soil=40, temp=27, rain=0, tank=80):
    return {"crop": crop, "soil_moisture": soil, "temperature": temp,
            "rain_forecast": rain, "tank_level": tank}


TESTS = [   # number, description, reading, expected decision
    ("T1", "Dry soil, water available", reading(), "IRRIGATE TODAY"),
    ("T2", "Moist soil", reading(soil=70), "DO NOT IRRIGATE"),
    ("T3", "Very dry soil", reading(soil=12), "IRRIGATE NOW"),
    ("T4", "Dry soil, rain expected", reading(rain=20), "WAIT FOR RAIN"),
    ("T5", "Very dry soil, rain expected", reading(soil=12, rain=20), "IRRIGATE NOW"),
    ("T6", "Dry soil, very hot day", reading(temp=39), "IRRIGATE NOW"),
    ("T7", "Dry soil, empty tank", reading(tank=5), "REFILL TANK"),
    ("T8", "Moist soil, empty tank", reading(soil=70, tank=5), "DO NOT IRRIGATE"),
    ("T9", "Soil reading missing", reading(soil=None), "CHECK SENSOR"),
    ("T10", "Soil reading impossible (140 %)", reading(soil=140), "CHECK SENSOR"),
    ("T11", "Tank reading missing", reading(tank=None), "CHECK TANK"),
    ("T12", "Temperature and rain missing", reading(temp=None, rain=None), "IRRIGATE TODAY"),
    ("T13", "Thirsty crop (rice) at 55 %", reading(crop="rice", soil=55), "IRRIGATE TODAY"),
    ("T14", "Hardy crop (cotton) at 40 %", reading(crop="cotton", soil=40), "DO NOT IRRIGATE"),
]


def example(number="T5"):
    _, title, values, _ = next(t for t in TESTS if t[0] == number)
    print(f"EXAMPLE {number}: {title}\nReadings: {values}")
    facts, trace = forward(RULES, prepare(values))
    print("\nFORWARD CHAINING")
    for step, t in enumerate(trace, 1):
        r = t["rule"]
        print(f"Step {step}: matching {', '.join(t['matching'])}")
        print(f"        {r['id']} fires: {r['then'][0]} = {r['then'][1]}, because {r['why']}")
    print(f"\nALERT [{COLOUR[facts['decision']]}]: {facts['decision']}")
    print("\nWHY NOT ANOTHER DECISION?")
    for other in COLOUR:
        if other != facts["decision"]:
            print(f"{other}: " + "; ".join(why_not(RULES, facts, "decision", other)))
    log = []
    answer = backward(RULES, "decision", prepare(values), log)
    print("\nBACKWARD CHAINING for the goal 'decision'")
    print("\n".join(log))
    print("Answer:", answer)


def test():
    passed = 0
    for number, title, values, expected in TESTS:
        result = forward(RULES, prepare(values))[0]["decision"]
        check = backward(RULES, "decision", prepare(values), [])
        ok = result == expected == check
        passed += ok
        print(f"{number:4}{title:34}{result:17}{'PASS' if ok else 'FAIL'}")
    print(f"{passed} of {len(TESTS)} tests passed")


def loop():
    circle = [{"id": "L1", "priority": 1, "if": [("a", "is", 1)], "then": ("b", 1)},
              {"id": "L2", "priority": 1, "if": [("b", "is", 1)], "then": ("a", 1)}]
    print("Circular rules: L1: IF a THEN b,  L2: IF b THEN a")
    facts, trace = forward(circle, {"a": 1})
    print("Forward, a is known:   fired", [t["rule"]["id"] for t in trace], "and stopped")
    log = []
    print("Backward, nothing known: b =", backward(circle, "b", {}, log))
    print("\n".join("   " + line for line in log))


def compare():
    situations = [prepare(s) for s in load_situations()]
    engine.checks = 0
    results = [forward(RULES, s)[0]["decision"] for s in situations]
    forward_checks = engine.checks
    engine.checks = 0
    answers = [backward(RULES, "decision", dict(s), []) for s in situations]
    backward_checks = engine.checks
    print(f"DECISIONS FOR {len(situations)} SITUATIONS")
    for name, count in Counter(results).most_common():
        print(f"{name:17}{count:5}{100 * count / len(situations):7.1f} %")
    same = sum(a == b for a, b in zip(results, answers))
    print(f"\nForward and backward agree: {same} of {len(situations)}")
    print(f"Conditions tested per situation: forward {forward_checks / len(situations):.1f}, "
          f"backward {backward_checks / len(situations):.1f}")
    upside_down = RULES[::-1]
    print("\nRULE LIST TURNED UPSIDE DOWN")
    for use in (True, False):
        changed = sum(forward(upside_down, s, use)[0].get("decision") != r
                      for s, r in zip(situations, results))
        print(f"{'With' if use else 'Without'} priorities: {changed} decisions changed")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "T5"
    if command in ("test", "loop", "compare"):
        {"test": test, "loop": loop, "compare": compare}[command]()
    else:
        example(command.upper())
