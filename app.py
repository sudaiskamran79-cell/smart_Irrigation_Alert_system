"""app.py - Streamlit dashboard.  Start with:  streamlit run app.py"""
from collections import Counter

import pandas as pd
import streamlit as st

from data_prep import build
from engine import BackwardEngine, ForwardEngine
from knowledge_base import FAO_P, RULES, crop_profile, prepare
from main import TEXT
from test_cases import BASE, CASES

st.set_page_config(page_title="Smart Irrigation Alert Engine", page_icon="💧", layout="wide")
CROPS = sorted({"rice", "maize", "chickpea", "kidneybeans", "pigeonpeas", "mothbeans", "mungbean",
                "blackgram", "lentil", "pomegranate", "banana", "mango", "grapes", "watermelon",
                "muskmelon", "apple", "orange", "papaya", "coconut", "cotton", "jute", "coffee"})
BOX = {"RED": st.error, "ORANGE": st.warning, "YELLOW": st.info, "GREEN": st.success}
# slot: (label, min, max, unit)
SENSORS = {"soil_moisture": ("Soil moisture, main probe", -20, 150, "%"),
           "soil_moisture_2": ("Soil moisture, backup probe", -20, 150, "%"),
           "temperature": ("Air temperature", 0, 50, "°C"),
           "humidity": ("Air humidity", 0, 100, "%"),
           "rain_forecast": ("Rain forecast, next 24 h", 0, 60, "mm"),
           "tank_level": ("Water tank level", 0, 100, "%"),
           "wind_speed": ("Wind speed", 0, 60, "km/h")}


def load_case():
    """Copy the chosen test case into the input controls."""
    reading = next((c[2] for c in CASES if c[0] == st.session_state.pick[:3]), BASE)
    for key, value in reading.items():
        if key in SENSORS:
            st.session_state[key + "_off"] = value is None
            st.session_state[key] = int(BASE[key] if value is None else value)
        else:
            st.session_state[key] = value if key == "crop" else bool(value)


@st.cache_data
def all_scenarios():
    rows = build()
    for row in rows:
        facts = ForwardEngine(RULES).run(prepare(row))
        row.update(decision=facts["decision"], alert=facts["alert"])
    return pd.DataFrame(rows)


if "crop" not in st.session_state:
    st.session_state.pick = "My own readings"
    load_case()

st.title("💧 Smart Irrigation Alert Engine")
st.caption("KRR project KRR-A11 · Sudais Kamran · 16024")

with st.sidebar:
    st.header("Farm readings")
    st.selectbox("Load an example", ["My own readings"] + [f"{c[0]}  {c[1]}" for c in CASES],
                 key="pick", on_change=load_case)
    st.selectbox("Crop", CROPS, key="crop")
    reading = {"crop": st.session_state.crop}
    for key, (label, low, high, unit) in SENSORS.items():
        off = st.session_state.get(key + "_off", False)
        st.slider(f"{label} ({unit})", low, high, key=key, disabled=off)
        st.checkbox("no reading", key=key + "_off")
        reading[key] = None if st.session_state[key + "_off"] else st.session_state[key]
    reading["raining_now"] = st.toggle("It is raining now", key="raining_now")

engine = ForwardEngine(RULES)
facts = engine.run(prepare(reading))
tab1, tab2, tab3, tab4 = st.tabs(["Alert", "How it was decided", "Rules", "2,200 farm scenarios"])

with tab1:
    BOX[facts["alert"]](f"### {TEXT[facts['decision']]}\n**Alert colour:** {facts['alert']}"
                        f" · **Decision:** {facts['decision']}"
                        + (f" · **Dose:** {facts['dose']}" if "dose" in facts else ""))
    c = st.columns(4)
    c[0].metric("Soil", facts.get("soil_state", "UNKNOWN"))
    c[1].metric("Irrigation need", facts.get("need", "UNKNOWN"))
    c[2].metric("Rain", facts["rain_outlook"].replace("_", " "))
    c[3].metric("Water tank", facts["water_status"])
    reasons = {r.id: r.reason for r in RULES}
    st.subheader("Why?")
    for slot, title in [("decision", "Decision"), ("need", "Crop need"), ("soil_state", "Soil"),
                        ("rain_outlook", "Rain"), ("water_status", "Tank"), ("reading_quality", "Sensors")]:
        if slot in facts:
            st.write(f"- **{title}:** {reasons[engine.memory[slot].source]}.")
    p = crop_profile(reading["crop"])
    st.caption(f"{reading['crop'].title()}: irrigate below {p['threshold']} % moisture, "
               f"critical below {p['critical']} %.")

with tab2:
    left, right = st.columns(2)
    left.subheader("Forward chaining: from readings to alert")
    left.dataframe(pd.DataFrame([{"Step": n, "Rule used": r.id, "New fact": f"{r.conclusion[0]} = {v}",
                                  "Rules that could fire": ", ".join(cs)} for n, cs, r, v in engine.trace]),
                   hide_index=True, width="stretch")
    if engine.defeated:
        left.caption("Matched but blocked: " + ", ".join(f"{r.id} by {b}" for r, b in engine.defeated))
    back = BackwardEngine(RULES)
    answer = back.ask("decision", prepare(reading))
    right.subheader("Backward chaining: from question to readings")
    right.write(f"Answer: **{answer}** · conditions tested: {back.tests} "
                f"(forward: {engine.tests}) · backtracks: {back.backtracks}")
    right.code("\n".join(back.log), language=None, height=330)
    st.subheader("Why not another decision?")
    other = st.selectbox("Choose a decision", [d for d in TEXT if d != facts["decision"]])
    st.code("\n".join(engine.why_not("decision", other)), language=None)

with tab3:
    fired = {t[2].id for t in engine.trace}
    table = pd.DataFrame([{"Rule": r.id, "Used now": "✔" if r.id in fired else "", "Group": r.group,
                           "Priority": r.priority,
                           "IF": " AND ".join(f"{s} {o}" + ("" if v is None else f" {v}") for s, o, v in r.conditions),
                           "THEN": f"{r.conclusion[0]} = {r.conclusion[1]}", "Meaning": r.reason} for r in RULES])
    st.dataframe(table, hide_index=True, width="stretch", height=560)
    st.caption(f"{len(RULES)} rules · {len(FAO_P)} crops use FAO-56 values, the others a default of 50 %.")

with tab4:
    data = all_scenarios()
    crop = st.selectbox("Crop filter", ["all crops"] + CROPS)
    view = data if crop == "all crops" else data[data.crop == crop]
    count = Counter(view.decision)
    st.bar_chart(pd.DataFrame({"Scenarios": count}), horizontal=True, color="#2a78d6")
    st.dataframe(view, hide_index=True, width="stretch")
    st.caption("Crop, temperature and humidity come from the Kaggle Crop Recommendation Dataset. "
               "Soil, tank, rain and wind readings are simulated.")
