"""experiments.py - produce every number used in the report (saved in outputs/results.json)."""
import itertools
import json
import time
from collections import Counter

from data_prep import build, load
from engine import BackwardEngine, ForwardEngine
from knowledge_base import RULES, crop_profile, prepare
from test_cases import CASES

build()
rows = load()
facts = [prepare(r) for r in rows]
res = {}

# 1. all scenarios, forward
fwd, t = [], time.perf_counter()
fired, conflict, cycles, defeated, tests = Counter(), 0, 0, 0, 0
for f in facts:
    e = ForwardEngine(RULES)
    fwd.append(e.run(f))
    fired.update(x[2].id for x in e.trace)
    conflict = max(conflict, *(len(x[1]) for x in e.trace))
    cycles += len(e.trace); defeated += len(e.defeated); tests += e.tests
res["forward_ms"] = 1000 * (time.perf_counter() - t) / len(facts)
res["fwd_tests"], res["fwd_fired"], res["fwd_defeated"] = tests/len(facts), cycles/len(facts), defeated/len(facts)
res["max_conflict_set"] = conflict
res["fired"] = {r.id: fired[r.id] for r in RULES}
res["decisions"] = Counter(x["decision"] for x in fwd)
res["alerts"] = Counter(x["alert"] for x in fwd)
res["dose"] = Counter(x.get("dose", "none") for x in fwd)
res["quality"] = Counter(x["reading_quality"] for x in fwd)

# 2. backward on the same scenarios
for goal in ("decision", "water_status"):
    b = BackwardEngine(RULES); t = time.perf_counter(); n = bt = same = 0
    for f, a in zip(facts, fwd):
        same += b.ask(goal, f) == a[goal]; n += b.tests; bt += b.backtracks
    res["back_" + goal] = dict(ms=1000*(time.perf_counter()-t)/len(facts), tests=n/len(facts),
                               backtracks=bt/len(facts), agree=same)

# 3. conflict-resolution strategies against the priority strategy
res["strategies"] = {}
for s in ("priority", "specificity", "order"):
    out = [ForwardEngine(RULES, s).run(f) for f in facts]
    ok = sum(ForwardEngine(RULES, s).run(prepare(c[2])).get("decision") == c[3] for c in CASES)
    diff = [(a["decision"], x.get("decision")) for a, x in zip(fwd, out) if a["decision"] != x.get("decision")]
    res["strategies"][s] = dict(changed=len(diff), cases=ok, top=[(a, b, n) for (a, b), n in Counter(diff).most_common(4)])

# 3b. rule order shuffled: does the answer depend on the order in which rules were typed?
import random
for s in ("priority", "order"):
    changed = []
    for seed in range(10):
        mixed = RULES[:]; random.Random(seed).shuffle(mixed)
        changed.append(sum(ForwardEngine(mixed, s).run(f).get("decision") != a["decision"] for f, a in zip(facts, fwd)))
    res["strategies"][s]["shuffled"] = changed

# 4. exhaustive completeness check: every combination of representative values
grid = dict(crop=["rice", "maize", None], soil_moisture=[None, -20, 10, 40, 60, 85, 95, 140],
            soil_moisture_2=[None, -20, 12, 45, 70, 95], temperature=[None, 10, 25, 34, 40],
            humidity=[None, 30, 70], rain_forecast=[None, 0, 20], raining_now=[None, False, True],
            tank_level=[None, -5, 5, 20, 70], wind_speed=[None, 10, 30])
total = undecided = disagree = unsafe = 0
combos = Counter()
for values in itertools.product(*grid.values()):
    f = prepare(dict(zip(grid, values)))
    b = BackwardEngine(RULES)
    d = b.ask("decision", f)
    total += 1; combos[d] += 1; undecided += d is None
    if d in ("IRRIGATE", "IRRIGATE_NOW"):      # safety: never pump without trusted soil AND tank data
        unsafe += f.get("tank_level") is None or not 10 <= f["tank_level"] <= 100 or b.facts.get("moisture") is None
    if total % 10 == 0:
        disagree += ForwardEngine(RULES).run(f).get("decision") != d
res["grid"] = dict(total=total, undecided=undecided, unsafe=unsafe, compared=total//10, disagree=disagree, by=combos)

# 5. simple controller used on many cheap kits: pump on if the main probe reads < 50
hit = Counter()
for r, a in zip(rows, fwd):
    m = r["soil_moisture"]; on = m is not None and m < 50
    eng = a["decision"].startswith("IRRIGATE")
    hit["simple_on"] += on; hit["engine_on"] += eng; hit["both"] += on and eng
    hit["missing_reading"] += m is None
    if on and not eng: hit["only_simple:" + a["decision"]] += 1
    if eng and not on: hit["only_engine:" + ("main probe missing or impossible" if m is None or m > 100 else "higher crop trigger")] += 1
res["simple"] = hit
json.dump(res, open("outputs/results.json", "w"), indent=1)
print(json.dumps(res, indent=1))
