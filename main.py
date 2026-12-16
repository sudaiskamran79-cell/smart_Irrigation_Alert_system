"""
main.py - run the Smart Irrigation Alert Engine.

  python main.py demo [T05]   full trace of one test case
  python main.py test         run the 16 test cases
  python main.py loops        loop-prevention demonstration
  python main.py data         run all 2,200 dataset scenarios
  python main.py ask          type your own sensor readings
"""
import sys
from collections import Counter

from engine import BackwardEngine, ForwardEngine, Rule
from knowledge_base import RULES, check_rules, prepare
from test_cases import BASE, CASES

TEXT = {"IRRIGATE_NOW": "Start irrigation immediately.", "IRRIGATE": "Irrigate today.",
        "NO_IRRIGATION": "Do not irrigate.", "DELAY_RAIN": "Wait for the forecast rain.",
        "HOLD_RAIN": "Keep the pump off while it rains.", "DELAY_WIND": "Wait until the wind drops.",
        "CHECK_SENSORS": "Inspect the soil probes before irrigating.",
        "CHECK_TANK": "Check the tank by hand before starting the pump.",
        "WATER_SHORTAGE": "Refill the tank urgently: the crop needs water."}


def alert(reading, full=True):
    engine = ForwardEngine(RULES)
    facts = engine.run(prepare(reading))
    if full:
        print("INPUT  ", {k: v for k, v in reading.items()})
        print("\nRULE FIRING TRACE (cycle | conflict set | selected -> new fact)")
        for cycle, conflict, rule, value in engine.trace:
            print(f" {cycle:>2} | {', '.join(conflict)} | {rule.id} -> {rule.conclusion[0]} = {value}")
    print(f"\n[{facts['alert']}] {facts['decision']}: {TEXT[facts['decision']]}"
          + (f" Dose: {facts['dose']}." if "dose" in facts else ""))
    if full:
        print("\nWHY?")
        print("\n".join("  " + x for x in engine.why("decision")))
        other = "NO_IRRIGATION" if facts["decision"].startswith("IRRIGATE") else "IRRIGATE"
        print(f"\nWHY NOT {other}?")
        print("\n".join("  " + x for x in engine.why_not("decision", other)))
        if engine.defeated:
            print("\nMATCHED BUT BLOCKED (slot already filled):",
                  ", ".join(f"{r.id} by {by}" for r, by in engine.defeated))
    return facts


def demo(case_id="T05"):
    _, title, reading, *_ = next(c for c in CASES if c[0] == case_id)
    print(f"=== {case_id}: {title} ===")
    alert(reading)
    back = BackwardEngine(RULES)
    answer = back.ask("decision", prepare(reading))
    print("\nBACKWARD CHAINING for the goal 'decision'")
    print("\n".join("  " + x for x in back.log))
    print(f"  answer: {answer}, failed rules (backtracks): {back.backtracks}")


def run_tests():
    passed = 0
    print(f"{'ID':4} {'Scenario':44} {'Decision':15} {'Dose':8} {'Alert':7} Result")
    for cid, title, reading, *expected in CASES:
        facts = ForwardEngine(RULES).run(prepare(reading))
        got = [facts.get("decision"), facts.get("dose"), facts.get("alert")]
        same = BackwardEngine(RULES).ask("decision", prepare(reading)) == got[0]
        ok = got == expected and same
        passed += ok
        print(f"{cid:4} {title:44} {got[0]:15} {str(got[1] or '-'):8} {got[2]:7} {'PASS' if ok else 'FAIL'}")
    print(f"{passed}/{len(CASES)} test cases passed (forward and backward agree)")
    return passed == len(CASES)


def loops():
    rules = [Rule("L1", "demo", 1, (("a", "==", 1),), ("b", 1), "b follows from a"),
             Rule("L2", "demo", 1, (("b", "==", 1),), ("a", 1), "a follows from b"),
             Rule("L3", "demo", 1, (("c", "==", 1),), ("a", 1), "a follows from c")]
    print("Circular rules: L1: a->b, L2: b->a, L3: c->a")
    back = BackwardEngine(rules)
    for given in ({}, {"c": 1}):
        fwd = ForwardEngine(rules)
        fwd.run(given)
        print(f"\nGiven {given}")
        print("  forward  fired:", [t[2].id for t in fwd.trace], "then stopped")
        print("  backward b =", back.ask("b", given))
        print("\n".join("    " + x for x in back.log))


def run_data():
    from data_prep import build, load
    build()
    count = Counter(ForwardEngine(RULES).run(prepare(r))["decision"] for r in load())
    for name, n in count.most_common():
        print(f"{name:15} {n:5}  {100 * n / sum(count.values()):5.1f} %")


def ask_user():
    print("Press Enter to leave a reading unknown.")
    reading = {}
    for key, example in BASE.items():
        raw = input(f"{key} (e.g. {example}): ").strip()
        try:
            reading[key] = (None if not raw else raw.lower() if key == "crop" else
                            raw.lower() in ("true", "yes", "y", "1") if key == "raining_now"
                            else float(raw))
        except ValueError:
            print("  not a number - stored as unknown")
            reading[key] = None
    alert(reading)


if __name__ == "__main__":
    check_rules()
    command = sys.argv[1] if len(sys.argv) > 1 else "demo"
    if command == "demo":
        demo(*sys.argv[2:3])
    elif command in ("test", "loops", "data", "ask"):
        {"test": run_tests, "loops": loops, "data": run_data, "ask": ask_user}[command]()
    else:
        print(__doc__)
