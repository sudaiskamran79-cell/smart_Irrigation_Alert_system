"""engine.py - the reasoning part. It works with any list of IF-THEN rules."""

checks = 0          # counts how many conditions were tested (used for the comparison)


def is_true(condition, facts):
    """Test one condition, for example ("soil", "is", "DRY")."""
    global checks
    checks += 1
    name, test, value = condition
    actual = facts.get(name)
    if test == "is missing":
        return actual is None
    if actual is None:              # no data: the condition cannot be true
        return False
    if test == "is":
        return actual == value
    if test == "is not":
        return actual != value
    if test == "below":
        return actual < value
    if test == "at least":
        return actual >= value


def forward(rules, start_facts, use_priority=True):
    """Forward chaining: from the sensor facts to the decision."""
    facts = dict(start_facts)
    trace = []
    while True:
        # 1. MATCH: which rules can fire and would add a NEW fact?
        matching = []
        for rule in rules:
            name = rule["then"][0]
            if name not in facts and all(is_true(c, facts) for c in rule["if"]):
                matching.append(rule)
        if not matching:            # nothing new can be learned, so stop
            return facts, trace
        # 2. SELECT: the rule with the highest priority wins
        best = matching[0]
        if use_priority:
            best = max(matching, key=lambda rule: rule["priority"])
        # 3. FIRE: add the new fact
        name, value = best["then"]
        facts[name] = value
        trace.append({"rule": best, "matching": [r["id"] for r in matching]})


def backward(rules, goal, facts, log, open_goals=()):
    """Backward chaining: from the question back to the sensor facts."""
    if goal in facts:
        return facts[goal]
    if goal in open_goals:          # we are already working on this goal: a loop
        log.append(f"LOOP found at '{goal}', stop this path")
        return None
    candidates = [rule for rule in rules if rule["then"][0] == goal]
    candidates.sort(key=lambda rule: -rule["priority"])
    for rule in candidates:
        for name, _, _ in rule["if"]:           # first find the facts this rule needs
            backward(rules, name, facts, log, open_goals + (goal,))
        if all(is_true(c, facts) for c in rule["if"]):
            facts[goal] = rule["then"][1]
            log.append(f"{rule['id']} works: {goal} = {facts[goal]}")
            return facts[goal]
        log.append(f"{rule['id']} fails, go back and try the next rule")
    return None


def why_not(rules, facts, name, value):
    """Explain why a conclusion was not reached."""
    reasons = []
    for rule in rules:
        if rule["then"] == (name, value):
            for condition in rule["if"]:
                if not is_true(condition, facts):
                    fact, test, wanted = condition
                    reasons.append(f"{rule['id']} needs: {fact} {test} {wanted or ''}".strip()
                                   + f", but {fact} = {facts.get(fact, 'no data')}")
    return reasons or ["All its conditions are true, but a rule with higher priority won."]
