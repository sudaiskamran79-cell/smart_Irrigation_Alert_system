"""
engine.py - a small, general-purpose inference engine.

It knows nothing about irrigation. It receives facts and rules and offers:
  * ForwardEngine   data driven : match -> select -> fire -> repeat
  * BackwardEngine  goal driven : prove a goal, backtracking over rules

Every rule has one conclusion (Horn-clause style):  IF c1 AND c2 ... THEN slot = value
Every slot holds one value, so the first rule that fills a slot wins.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    group: str
    priority: int          # larger number = selected first
    conditions: tuple      # ((slot, operator, value), ...)
    conclusion: tuple      # (slot, value)
    reason: str            # sentence shown to the farmer


@dataclass
class Fact:
    value: object
    source: str            # "input" or the id of the rule that derived it
    step: int              # cycle in which the fact appeared


def resolve(value, facts):
    """'@threshold' means 'the current value of the slot threshold'."""
    if isinstance(value, str) and value.startswith("@"):
        return facts.get(value[1:])
    return value


def test(condition, facts):
    """Return True, False or None. None means: not enough data to decide."""
    slot, op, raw = condition
    if op == "unknown":
        return facts.get(slot) is None
    left = facts.get(slot)
    if left is None:
        return None
    if op == "known":
        return True
    if op == "in":
        return left in raw
    if op == "between":
        return raw[0] <= left <= raw[1]
    if op == "outside":
        return not (raw[0] <= left <= raw[1])
    right = resolve(raw, facts)
    if right is None:
        return None
    if op in ("==", "!="):
        return (left == right) == (op == "==")
    return {"<": left < right, "<=": left <= right,
            ">": left > right, ">=": left >= right}[op]


def show(condition):
    slot, op, value = condition
    return f"{slot} is {op}" if op in ("known", "unknown") else f"{slot} {op} {value}"


class ForwardEngine:
    """Forward chaining with conflict resolution and repeated-fact prevention."""

    def __init__(self, rules, strategy="priority", max_cycles=200):
        self.rules = list(rules)
        self.strategy = strategy
        self.max_cycles = max_cycles

    def _key(self, rule):
        """Sort key of the conflict set. The smallest key is selected."""
        recency = max((self.memory[s].step for s, _, _ in rule.conditions
                       if s in self.memory), default=0)
        order = self.rules.index(rule)
        if self.strategy == "priority":
            return (-rule.priority, -len(rule.conditions), -recency, order)
        if self.strategy == "specificity":
            return (-len(rule.conditions), -recency, order)
        return (order,)                                   # "order"

    def run(self, inputs):
        self.memory = {k: Fact(v, "input", 0) for k, v in inputs.items()
                       if v is not None}
        self.trace, self.defeated, self.tests = [], [], 0
        used = set()                                      # refraction
        for cycle in range(1, self.max_cycles + 1):
            facts = {k: f.value for k, f in self.memory.items()}
            # 1. MATCH
            conflict_set = []
            for rule in self.rules:
                if rule.id in used:
                    continue
                ok = True
                for condition in rule.conditions:
                    self.tests += 1
                    if test(condition, facts) is not True:
                        ok = False
                        break
                if not ok:
                    continue
                slot = rule.conclusion[0]
                if slot in self.memory:                   # repeated-fact prevention
                    used.add(rule.id)
                    self.defeated.append((rule, self.memory[slot].source))
                    continue
                conflict_set.append(rule)
            if not conflict_set:
                break                                     # fixed point reached
            # 2. SELECT
            rule = min(conflict_set, key=self._key)
            # 3. FIRE
            slot, value = rule.conclusion
            value = resolve(value, facts)
            self.memory[slot] = Fact(value, rule.id, cycle)
            used.add(rule.id)
            self.trace.append((cycle, [r.id for r in conflict_set], rule, value))
        return {k: f.value for k, f in self.memory.items()}

    # ---------------- explanations ----------------
    def why(self, slot, depth=0):
        """Explain HOW a conclusion was reached, down to the sensor facts."""
        if slot not in self.memory:
            return [f"{'  ' * depth}{slot} = unknown"]
        fact = self.memory[slot]
        line = f"{'  ' * depth}{slot} = {fact.value}"
        if fact.source == "input":
            return [line + "   [input]"]
        rule = next(r for r in self.rules if r.id == fact.source)
        lines = [line + f"   [{rule.id}: {rule.reason}]"]
        names = []
        for s, _, v in rule.conditions:
            names.append(s)
            if isinstance(v, str) and v.startswith("@"):
                names.append(v[1:])
        for name in dict.fromkeys(names):
            lines += self.why(name, depth + 1)
        return lines

    def why_not(self, slot, value):
        """Explain why a conclusion was NOT reached."""
        facts = {k: f.value for k, f in self.memory.items()}
        lines = []
        for rule in self.rules:
            if rule.conclusion != (slot, value):
                continue
            failed = [(c, test(c, facts)) for c in rule.conditions]
            failed = [(c, r) for c, r in failed if r is not True]
            if failed:
                for c, r in failed:
                    state = "no data" if r is None else f"actual value is {facts.get(c[0])}"
                    lines.append(f"{rule.id} failed: needs {show(c)} ({state})")
            elif self.memory[slot].source != rule.id:
                lines.append(f"{rule.id} matched but lost to the higher-priority "
                             f"rule {self.memory[slot].source}")
        return lines or [f"no rule concludes {slot} = {value}"]


class BackwardEngine:
    """Backward chaining with backtracking, memory of results and loop prevention."""

    def __init__(self, rules):
        self.by_slot = {}
        for order, rule in enumerate(rules):
            self.by_slot.setdefault(rule.conclusion[0], []).append((order, rule))
        for slot in self.by_slot:     # same preference order as the forward engine
            self.by_slot[slot].sort(key=lambda x: (-x[1].priority,
                                                   -len(x[1].conditions), x[0]))

    def ask(self, goal, inputs):
        """Find the value of the goal slot (None if it cannot be derived)."""
        self.facts = {k: v for k, v in inputs.items() if v is not None}
        self.failed, self.stack, self.log, self.tests = set(), [], [], 0
        self.backtracks = 0
        return self._solve(goal)

    def prove(self, goal, value, inputs):
        return self.ask(goal, inputs) == value

    def _say(self, text):
        self.log.append("  " * len(self.stack) + text)

    def _solve(self, slot):
        if slot in self.facts:
            return self.facts[slot]
        if slot in self.failed or slot not in self.by_slot:
            return None
        if slot in self.stack:                            # loop prevention
            self._say(f"LOOP on {slot}: branch abandoned")
            return None
        self._say(f"GOAL {slot}?")
        self.stack.append(slot)
        answer = None
        for _, rule in self.by_slot[slot]:
            self._say(f"try {rule.id}")
            if all(self._check(c) for c in rule.conditions):
                value = rule.conclusion[1]
                if isinstance(value, str) and value.startswith("@"):
                    value = self._solve(value[1:])
                answer = value
                self._say(f"{rule.id} succeeds: {slot} = {answer}")
                break
            self.backtracks += 1                          # go back, try next rule
        self.stack.pop()
        if answer is None:
            if not self.stack:
                self.failed.add(slot)
        else:
            self.facts[slot] = answer
        return answer

    def _check(self, condition):
        slot, op, raw = condition
        self._solve(slot)
        if isinstance(raw, str) and raw.startswith("@"):
            self._solve(raw[1:])
        self.tests += 1
        result = test(condition, self.facts)
        if result is not True:
            self._say(f"fails: {show(condition)}"
                      + (" (no data)" if result is None else ""))
        return result is True
