import streamlit as st
import math
import time
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(page_title="Smart Solar Home", layout="wide")

SOLAR_MAX = 3.0
BATTERY_CAP = 5.0
GRID_BUY = 7.0
GRID_SELL = 3.5
TIME_MULT = 60
DT_HR = TIME_MULT / 3600

PRIORITY = {
    "Fridge": 0.2,
    "Fan": 0.075,
    "Light": 0.02
}

SOCKET_APPLIANCES = {
    "None": 0.0,
    "Washing Machine": 1.0,
    "AC": 1.8,
    "Heater": 2.5
}

if "start_time" not in st.session_state:
    st.session_state.start_time = time.time()
    st.session_state.battery = 2.5
    st.session_state.grid_cost = 0.0
    st.session_state.solar_earn = 0.0
    st.session_state.history = []

elapsed = time.time() - st.session_state.start_time
sim_time = datetime(2026, 1, 1, 6, 0, 0) + timedelta(seconds=elapsed * TIME_MULT)

def solar_kw(h):
    if 7 <= h <= 18:
        return round(min(SOLAR_MAX, SOLAR_MAX * math.sin((h - 7)/11 * math.pi)), 2)
    return 0.0

solar_out = solar_kw(sim_time.hour + sim_time.minute / 60)

st.title("🏠 Smart Solar Home Dashboard")

st.markdown(f"""
### 🕒 Simulated Date & Time
**{sim_time.strftime('%d %b %Y | %I:%M %p')}**
*(1 second = 1 simulated minute)*
""")

left, right = st.columns(2)

with left:
    fridge_on = st.checkbox("Fridge ON", True)
    fans = st.number_input("Fans ON", 0, 10, 2)
    lights = st.number_input("Lights ON", 0, 20, 4)

with right:
    socket1 = st.selectbox("Socket 1", SOCKET_APPLIANCES.keys())
    socket2 = st.selectbox("Socket 2", SOCKET_APPLIANCES.keys())
    socket3 = st.selectbox("Socket 3", SOCKET_APPLIANCES.keys())

priority_load = (
    (PRIORITY["Fridge"] if fridge_on else 0) +
    fans * PRIORITY["Fan"] +
    lights * PRIORITY["Light"]
)

socket_loads = {
    "Socket 1": SOCKET_APPLIANCES[socket1],
    "Socket 2": SOCKET_APPLIANCES[socket2],
    "Socket 3": SOCKET_APPLIANCES[socket3]
}

solar_rem = solar_out
grid_kw = 0
battery_used = 0

if priority_load <= solar_rem:
    solar_rem -= priority_load
    priority_source = "SOLAR"
else:
    deficit = priority_load - solar_rem
    solar_rem = 0
    energy_needed = deficit * DT_HR
    if st.session_state.battery >= energy_needed:
        st.session_state.battery -= energy_needed
        battery_used = deficit
        priority_source = "BATTERY"
    else:
        grid_kw += deficit
        priority_source = "GRID"

socket_sources = {}

for name, load in sorted(socket_loads.items(), key=lambda x: x[1]):
    if load == 0:
        socket_sources[name] = "OFF"
    elif load <= solar_rem:
        solar_rem -= load
        socket_sources[name] = "SOLAR"
    else:
        grid_kw += load
        socket_sources[name] = "GRID"

solar_energy = solar_rem * DT_HR

if solar_energy > 0:
    if st.session_state.battery < BATTERY_CAP:
        st.session_state.battery += solar_energy
    else:
        st.session_state.solar_earn += solar_energy * GRID_SELL

st.session_state.grid_cost += grid_kw * DT_HR * GRID_BUY

net_profit = st.session_state.solar_earn - st.session_state.grid_cost

st.markdown("---")

c1, c2 = st.columns(2)

c1.markdown(f"""
### 🌞 Solar
Output: `{solar_out} kW`  
Remaining: `{round(solar_rem,2)} kW`
""")

c1.markdown(f"""
### 🔋 Battery
`{round(st.session_state.battery,2)} / {BATTERY_CAP} kWh`
""")

c2.markdown("### 🔌 Individual Socket Status")

c2.write(f"Priority Loads (Fridge/Fans/Lights): **{priority_source}**")

for s, src in socket_sources.items():
    c2.write(f"{s}: **{src}**")

c2.markdown(f"""
### 💰 Financials
Grid Cost: ₹ `{round(st.session_state.grid_cost,2)}`
Solar Earned: ₹ `{round(st.session_state.solar_earn,2)}`
Net Profit: ₹ `{round(net_profit,2)}`
""")

st.session_state.history.append({
    "Time": sim_time,
    "Solar kW": solar_out,
    "Grid kW": grid_kw,
    "Net Profit": net_profit
})

df = pd.DataFrame(st.session_state.history).set_index("Time")

st.line_chart(df[["Solar kW", "Grid kW"]])
st.line_chart(df[["Net Profit"]])

time.sleep(1)
st.rerun()