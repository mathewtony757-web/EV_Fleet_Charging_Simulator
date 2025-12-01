import datetime as dt
import random

# --- 1. CONFIGURATION (Enterprise Agent Settings) ---
# Time-of-Use (TOU) Pricing for the enterprise facility
TOU_RATES_KWH = {
    'PEAK': 0.25,     # 10:00 - 18:00
    'OFF_PEAK': 0.15, # 00:00 - 06:00 & 22:00 - 00:00
    'MID': 0.20       # All other times
}
STATION_MAX_POWER_KW = 50.0 # Max power station can draw (DC Fast Charger example)
FACILITY_MAX_LOAD_KW = 250.0 # Total facility capacity available for charging
CURRENT_ACTIVE_LOAD_KW = 0.0 # Load currently being drawn by other active stations

# --- 2. CORE LOGIC FUNCTIONS ---

def get_current_rate(timestamp):
    """Determines the rate based on the hour of the day (simulated TOU)."""
    hour = timestamp.hour
    if 10 <= hour < 18:
        return 'PEAK', TOU_RATES_KWH['PEAK']
    elif hour < 6 or hour >= 22:
        return 'OFF_PEAK', TOU_RATES_KWH['OFF_PEAK']
    else:
        return 'MID', TOU_RATES_KWH['MID']

def check_load_availability(requested_power):
    """Checks if the facility can safely support the requested power draw."""
    global CURRENT_ACTIVE_LOAD_KW
    
    remaining_capacity = FACILITY_MAX_LOAD_KW - CURRENT_ACTIVE_LOAD_KW
    
    if requested_power <= remaining_capacity:
        return True, requested_power
    elif remaining_capacity > 0:
        # Load management: Step down the requested power to fit capacity
        print(f"[LOAD MGMT] Requested {requested_power:.2f}kW, available {remaining_capacity:.2f}kW. De-rating to {remaining_capacity:.2f}kW.")
        return True, remaining_capacity
    else:
        # Insufficient capacity
        return False, 0.0

def start_charge_session(vehicle_id, station_id, requested_power_kw):
    """Initiates a charge session."""
    
    # 1. Load Check
    is_available, granted_power_kw = check_load_availability(requested_power_kw)
    
    if not is_available:
        print(f"[ERROR] Station {station_id}: Cannot start session. Facility load limit exceeded.")
        return None

    # 2. Session Start
    global CURRENT_ACTIVE_LOAD_KW
    CURRENT_ACTIVE_LOAD_KW += granted_power_kw
    
    start_time = dt.datetime.now()
    rate_name, rate_value = get_current_rate(start_time)

    session_data = {
        'session_id': random.randint(10000, 99999),
        'station_id': station_id,
        'vehicle_id': vehicle_id,
        'start_time': start_time.strftime("%Y-%m-%d %H:%M:%S"),
        'granted_power_kw': granted_power_kw,
        'initial_load_kw': CURRENT_ACTIVE_LOAD_KW - granted_power_kw, # For tracking
        'rate_name': rate_name,
        'rate_value': rate_value,
        'is_active': True
    }
    
    print(f"\n--- SESSION STARTED (ID: {session_data['session_id']}) ---")
    print(f"Vehicle: {vehicle_id} | Power Granted: {granted_power_kw:.2f} kW")
    print(f"Current Facility Load: {CURRENT_ACTIVE_LOAD_KW:.2f} kW / {FACILITY_MAX_LOAD_KW:.2f} kW")
    print(f"Rate: {rate_name} (${rate_value}/kWh)")
    return session_data

def end_charge_session(session_data, duration_hours, avg_power_kw):
    """Terminates a charge session and calculates final costs/energy."""
    
    if not session_data or not session_data.get('is_active'):
        print("[ERROR] Invalid or inactive session data.")
        return None

    # 1. Energy Calculation
    energy_used_kwh = avg_power_kw * duration_hours
    
    # 2. Cost Calculation
    cost_per_kwh = session_data['rate_value']
    total_cost = energy_used_kwh * cost_per_kwh
    
    # 3. Load Adjustment
    global CURRENT_ACTIVE_LOAD_KW
    CURRENT_ACTIVE_LOAD_KW -= session_data['granted_power_kw']
    
    # Ensure load doesn't go below zero due to simulation logic
    CURRENT_ACTIVE_LOAD_KW = max(0, CURRENT_ACTIVE_LOAD_KW) 

    # 4. Final Data
    session_data.update({
        'end_time': dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'is_active': False,
        'duration_hours': duration_hours,
        'energy_used_kwh': energy_used_kwh,
        'total_cost': total_cost
    })

    print(f"\n--- SESSION ENDED (ID: {session_data['session_id']}) ---")
    print(f"Duration: {duration_hours:.2f} hours")
    print(f"Energy Used: {energy_used_kwh:.2f} kWh")
    print(f"Total Cost: ${total_cost:.2f} (at {session_data['rate_name']} rate)")
    print(f"New Facility Load: {CURRENT_ACTIVE_LOAD_KW:.2f} kW")
    return session_data

# --- 3. EXECUTION EXAMPLE (Simulating a Fleet Day) ---

print("=== EV FLEET CHARGING SIMULATOR START ===")

# A. Start Station 1 (High Power)
session1 = start_charge_session('FLEET_V001', 'STN_A01', 50.0)

# B. Start Station 2 (Moderate Power)
session2 = start_charge_session('FLEET_V002', 'STN_B02', 40.0)

# C. Start Station 3 (Testing Load Management/De-rating)
# Requesting 200kW, but only 250 - (50+40) = 160kW is available.
session3 = start_charge_session('FLEET_V003', 'STN_C03', 200.0)

# D. Start Station 4 (Should be denied due to max load)
# Total load will be 250kW (50+40+160). Requesting 10kW more.
# Must update global load state after session3
if session3:
    CURRENT_ACTIVE_LOAD_KW = 250.0 # Force max load for next test
session4 = start_charge_session('FLEET_V004', 'STN_D04', 10.0)


# E. End Station 1
# Simulate charge of 3 hours at 45kW average power
if session1 and session1['is_active']:
    final_session1 = end_charge_session(session1, duration_hours=3.0, avg_power_kw=45.0)

# F. Start Station 4 (Retry after load released)
# 50kW released, so 50kW is now available.
session4_retry = start_charge_session('FLEET_V004', 'STN_D04', 40.0)

print("\n=== EV FLEET CHARGING SIMULATOR END ===")
