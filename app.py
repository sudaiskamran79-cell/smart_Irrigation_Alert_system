"""app.py - the dashboard. Start it with:  streamlit run app.py"""
from collections import Counter

import pandas as pd
import streamlit as st

from data import load_situations
from engine import backward, forward, why_not
from rules import COLOUR, HARDY, RULES, THIRSTY, prepare

st.set_page_config(page_title="Smart Irrigation Alert Engine", page_icon="💧", layout="wide")
st.title("💧 Smart Irrigation Alert Engine")
st.caption("KRR project KRR-A11 · Sudais Kamran · 16024")


def sensor(label, low, high, start, unit):
    """A slider with a box that acts as a broken sensor."""
    value = st.sidebar.slider(f"{label} ({unit})", low, high, start)
    broken = st.sidebar.checkbox(f"{label}: no reading")
    return None if broken else value


# 1. The readings
st.sidebar.header("Farm readings")
reading = {
    "crop": st.sidebar.selectbox("Crop", ["maize", "chickpea", "mango"] + THIRSTY + HARDY),
    "soil_moisture": sensor("Soil moisture", 0, 100, 40, "%"),
    "temperature": sensor("Temperature", 0, 50, 27, "°C"),
    "rain_forecast": sensor("Rain forecast", 0, 60, 0, "mm"),
    "tank_level": sensor("Tank level", 0, 100, 80, "%"),
}

# 2. The reasoning
start = prepare(reading)
facts, trace = forward(RULES, start)
decision = facts["decision"]

alert_tab, steps_tab, rules_tab, data_tab = st.tabs(["Alert", "Steps", "Rules", "2,200 situations"])

with alert_tab:
    box = {"RED": st.error, "ORANGE": st.warning, "YELLOW": st.info, "GREEN": st.success}
    box[COLOUR[decision]](f"## {decision}\nAlert colour: **{COLOUR[decision]}**")
    st.subheader("Why?")
    for step in trace:
        rule = step["rule"]
        st.write(f"- **{rule['then'][0]} = {rule['then'][1]}**, because {rule['why']} ({rule['id']})")
    st.subheader("Why not another decision?")
    other = st.selectbox("Choose a decision", [d for d in COLOUR if d != decision])
    for reason in why_not(RULES, facts, "decision", other):
        st.write("- " + reason)

with steps_tab:
    left, right = st.columns(2)
    left.subheader("Forward chaining")
    left.write("From the readings to the decision")
    left.table(pd.DataFrame([{"Matching rules": ", ".join(s["matching"]), "Rule that fires": s["rule"]["id"],
                              "New fact": " = ".join(s["rule"]["then"])} for s in trace],
                            index=range(1, len(trace) + 1)))
    log = []
    backward(RULES, "decision", dict(start), log)
    right.subheader("Backward chaining")
    right.write("From the question back to the readings")
    right.code("\n".join(log), language=None)

with rules_tab:
    st.table(pd.DataFrame([{"Rule": r["id"], "Priority": r["priority"],
                            "IF": " AND ".join(f"{n} {t} {v or ''}".strip() for n, t, v in r["if"]),
                            "THEN": " = ".join(r["then"])} for r in RULES]).set_index("Rule"))

with data_tab:
    results = [forward(RULES, prepare(s))[0]["decision"] for s in load_situations()]
    st.bar_chart(pd.Series(Counter(results), name="Situations"), horizontal=True)
    st.caption("Crop and temperature come from the Kaggle Crop Recommendation Dataset. "
               "Soil, rain and tank readings are simulated.")
