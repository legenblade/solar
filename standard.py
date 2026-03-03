import streamlit as st
import time
import random
import math
from datetime import datetime, timedelta

st.set_page_config(page_title="Smart Solar–Grid–Battery Dashboard", layout="wide")


# USER SETTINGS rate change karna

GRID_BUY_RATE = 7.5
GRID_SELL_RATE = 3
BATTERY_CAPACITY = 2.5
BATTERY_MIN_RESERVE = 0
STICKY_GRID_SECONDS = 25 #time to change between grid and solar 25 seconds 

SIMULATION_START = datetime(2026, 1, 1, 18, 0, 0)   # start 8am
TIME_MULTIPLIER = 120   # 1 real second = 120 sim seconds = 2 sim minute

battery_energy = 2.0
last_grid_use_time = 0

totals = {
    "grid_import_kWh": 0,
    "solar_used_kWh": 0,
    "solar_export_kWh": 0,
    "grid_cost": 0,
    "solar_revenue": 0,
}

#SIMULATION
def read_solar_kw(sim_time):
    """Solar curve based on simulated time — peak = 2kW"""
    hour = sim_time.hour + sim_time.minute/60
    if 7 <= hour <= 18:
        peak = 2  #  MAX 2 kW 
        return max(0, peak * math.sin((hour - 7)/11 * math.pi))
    return 0

def read_grid_voltage():
    return random.uniform(210, 240)

def read_load_kw():
    return random.uniform(0.5, 2.0)

# FIXED UI AREAS
st.title("🌞 Smart Solar • Grid • Battery — Real-Time Simulation ")

left, right = st.columns(2)

time_box = st.empty()
live_box = left.empty()
cost_box = right.empty()
chart = st.line_chart()

start_real_time = time.time()

#  LIVE LOOP 
while True:

    #  Calculate simulated time 
    elapsed_real_seconds = time.time() - start_real_time
    elapsed_sim_seconds = elapsed_real_seconds * TIME_MULTIPLIER
    sim_time = SIMULATION_START + timedelta(seconds=elapsed_sim_seconds)

    # 1 simulated second in hours:
    interval_hr = (1 * TIME_MULTIPLIER) / 3600

    solar_kw = read_solar_kw(sim_time)
    grid_v = read_grid_voltage()
    load_kw = read_load_kw()

    solar_energy = solar_kw * interval_hr
    load_energy = load_kw * interval_hr

    active_source = "SOLAR"

    # ENERGY LOGIC
    if solar_kw >= load_kw:

        totals["solar_used_kWh"] += load_energy
        surplus = solar_energy - load_energy

        if battery_energy < BATTERY_CAPACITY:
            battery_energy += surplus
        else:
            totals["solar_export_kWh"] += surplus
            totals["solar_revenue"] += surplus * GRID_SELL_RATE

    else:
        if solar_kw > 0:
            totals["solar_used_kWh"] += solar_energy

        remaining = load_energy - solar_energy

        if battery_energy > BATTERY_MIN_RESERVE:
            discharge = min(remaining, battery_energy)
            battery_energy -= discharge
            remaining -= discharge

        if remaining > 0:
            now = time.time()
            active_source = "GRID"
            totals["grid_import_kWh"] += remaining
            totals["grid_cost"] += remaining * GRID_BUY_RATE
            last_grid_use_time = now

    #GUI 
    time_box.markdown(f"""
    ### 🕒 Simulated Time  
    **{sim_time.strftime('%Y-%m-%d  %I:%M:%S %p')}**
    *(1 real-time minute = 1 simulated hour)*
    """)

    live_box.markdown(f"""
    ### 🔌 Live Power Values
    **Solar Output:** `{round(solar_kw,2)} kW`  
    **Load Demand:** `{round(load_kw,2)} kW`  
    **Battery Storage:** `{round(battery_energy,2)} kWh / {BATTERY_CAPACITY} kWh`  
    **Grid Voltage:** `{round(grid_v,1)} V`  
    **Active Supply Source:** `{active_source}`  
    """)

    cost_box.markdown(f"""
    ### 💰 Cost & Savings — Running Total
    **Grid Energy Imported:** `{round(totals['grid_import_kWh'],3)} kWh`  
    **Solar Energy Used Locally:** `{round(totals['solar_used_kWh'],3)} kWh`  
    **Solar Exported to Grid:** `{round(totals['solar_export_kWh'],3)} kWh`  

    **Money Paid to Grid:** `₹ {round(totals['grid_cost'],2)}`  
    **Money Earned From Solar Export:** `₹ {round(totals['solar_revenue'],2)}`  

    **Net Savings:** `₹ {round(totals['solar_revenue']-totals['grid_cost'],2)}`  
    """)

    chart.add_rows({
        "Solar kW":[solar_kw],
        "Load kW":[load_kw]
    })

    time.sleep(1)