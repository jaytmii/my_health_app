from dotenv import load_dotenv
load_dotenv()
from auth import FitbitAuthentication
import db as db
from db import PSQLClient
from fitbit_wrapper import (FitbitActivities, 
                            FitbitNutrition, 
                            FitbitBreathingRate, 
                            FitbitCardio, 
                            FitbitO2, 
                            FitbitSleep, 
                            FitbitTemperature,
                            FitbitBody)
import time
from datetime import datetime, timedelta
import utils as ut
import pandas as pd
import sys

log_path = ut.get_safe_path("run_logs/console_log.txt")
sys.stdout = open(log_path, 'w')
sys.stderr = sys.stdout


fitbit_auth = FitbitAuthentication()
auth = fitbit_auth.load_token()

token = fitbit_auth.refresh_access_token(auth['refresh_token'])
fitbit_auth.store_auth_tokens(token)
headers = fitbit_auth.get_api_headers()

# ── instantiate wrappers ──────────────────────────────────────────
activities = FitbitActivities()
nutrition = FitbitNutrition()
br = FitbitBreathingRate()
cardio = FitbitCardio()
o2 = FitbitO2()
sleep = FitbitSleep()
temperature = FitbitTemperature()
body = FitbitBody()
client = PSQLClient()
engine = client.get_engine()

# ── SEED DATE_DIM ──────────────────────────────────────────
# dates = pd.date_range('2020-01-01', '2030-12-31')
# dim_date = pd.DataFrame({
#     'date':         dates,
#     'day_of_week':  dates.dayofweek,
#     'day_name':     dates.strftime('%A'),
#     'week_of_year': dates.isocalendar().week.astype(int),
#     'month':        dates.month,
#     'month_name':   dates.strftime('%B'),
#     'quarter':      dates.quarter,
#     'year':         dates.year,
#     'is_weekend':   dates.dayofweek >= 5
# })

# dim_date.to_sql('dim_date', con=engine, if_exists='append', index=False)
# print(f"Seeded {len(dim_date)} rows into dim_date")




def throttle():
    time.sleep(2)
# ── execution tracking ───────────────────────────────────────────
start_date = datetime.now().date()
yesterday = start_date - timedelta(days=1)
start_time = datetime.now()
# calculate expected API calls
SINGLE_CALLS = 9        # active_zones, activities_by_type, total_calories, 
                        # heart_rate, vo2, breathing_rate, o2, sleep, skin_temp
ACTIVITY_LOG_CALLS = 1  # paginated internally
FOOD_CALLS = 1         

TOTAL_EXPECTED_CALLS = SINGLE_CALLS + ACTIVITY_LOG_CALLS + FOOD_CALLS
# = 11

print(f"Backfill started at: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Expected API calls: {TOTAL_EXPECTED_CALLS}")
print("-" * 50)

# ── CATCH-UP RANGES (as of 2026-04-19) ──────────────────────────
ACTIVE_ZONES_CATCHUP     = (f'{yesterday}', f'{yesterday}')   # was behind by 1 day extra
ACTIVITY_LOGS_CATCHUP    = yesterday                   # paginated, uses start date only
STANDARD_CATCHUP         = (f'{yesterday}', f'{yesterday}')   # all other tables

start_date, end_date = STANDARD_CATCHUP


try:
    ## FACT_BODY_COMPOSITION
    print("Starting FACT_BODY_COMPOSITION catchup")
    df = body.get_full_body_composition(headers, *ACTIVE_ZONES_CATCHUP)
    db.write_to_sql(df, 'fact_body_composition', engine)
    print("FACT_BODY_COMPOSITION done")
except Exception as e:
    print(f"FACT_BODY_COMPOSITION FAILED: {e}")
finally:
    throttle()

try:
    ## FACT_ACTIVE_ZONES
    print("Starting FACT_ACTIVE_ZONES catchup")
    df = activities.get_active_zone_minutes(headers, *ACTIVE_ZONES_CATCHUP)
    db.write_to_sql(df, 'fact_active_zones', engine)
    print("FACT_ACTIVE_ZONES done")
except Exception as e:
    print(f"FACT_ACTIVE_ZONES FAILED: {e}")
finally:
    throttle()


try:
    ## FACT_ACTIVITIES_BY_TYPE
    print("Starting FACT_ACTIVITIES_BY_TYPE catchup")
    df = activities.get_activity_values_by_type(headers, start_date, end_date)
    db.write_to_sql(df, 'fact_activities_by_type', engine)
    print("FACT_ACTIVITIES_BY_TYPE done")
except Exception as e:
    print(f"FACT_ACTIVITIES_BY_TYPE FAILED: {e}")
finally:
    throttle()

## FACT_TOTAL_CALORIES
try:
    print("Starting FACT_TOTAL_CALORIES catchup")
    df = activities.get_total_calories(headers, start_date, end_date)
    db.write_to_sql(df, 'fact_total_calories', engine)
    print("FACT_TOTAL_CALORIES done")
except Exception as e:
    print(f"FACT_TOTAL_CALORIES FAILED: {e}")
finally:
    throttle()

## FACT_ACTIVITY_HEART_RATE_LEVELS
try:
    print("Starting FACT_ACTIVITY_HEART_RATE_LEVELS catchup")
    df = activities.get_heart_rate_activities(headers, start_date, end_date)
    db.write_to_sql(df, 'fact_activity_heart_rate_levels', engine)
    print("FACT_ACTIVITY_HEART_RATE_LEVELS done")
except Exception as e:
    print(f"FACT_ACTIVITY_HEART_RATE_LEVELS FAILED: {e}")
finally:
    throttle()

## FACT_VO2_LOGS
try:
    print("Starting FACT_VO2_LOGS catchup")
    df = cardio.get_vo2_max_log(headers, start_date, end_date)
    db.write_to_sql(df, 'fact_vo2_logs', engine)
    print("FACT_VO2_LOGS done")
except Exception as e:
    print(f"FACT_VO2_LOGS FAILED: {e}")
finally:
    throttle()

## FACT_BREATHING_RATE
try:
    print("Starting FACT_BREATHING_RATE catchup")
    df = br.get_breathing_rate(headers, start_date, end_date)
    db.write_to_sql(df, 'fact_breathing_rate', engine)
    print("FACT_BREATHING_RATE done")
except Exception as e:
    print(f"FACT_BREATHING_RATE FAILED: {e}")
finally:
    throttle()

## FACT_O2_STATS
try:
    print("Starting FACT_O2_STATS catchup")
    df = o2.get_o2_stats(headers, start_date, end_date)
    db.write_to_sql(df, 'fact_o2_stats', engine)
    print("FACT_O2_STATS done")
except Exception as e:
    print(f"FACT_O2_STATS FAILED: {e}")
finally:
    throttle()

## FACT_ACTIVITY_LOGS
try:
    print("Starting FACT_ACTIVITY_LOGS catchup")
    df = activities.get_activities_log(headers, ACTIVITY_LOGS_CATCHUP)
    db.write_to_sql(df, 'fact_activity_logs', engine)
    print("FACT_ACTIVITY_LOGS done")
except Exception as e:
    print(f"FACT_ACTIVITY_LOGS FAILED: {e}")
finally:
    throttle()

## FACT_SLEEP_LOGS
try:
    print("Starting FACT_SLEEP_LOGS catchup")
    df = sleep.get_sleep_logs(headers, start_date, end_date)
    db.write_to_sql(df, 'fact_sleep_logs', engine)
    print("FACT_SLEEP_LOGS done")
except Exception as e:
    print(f"FACT_SLEEP_LOGS FAILED: {e}")
finally:
    throttle()

## FACT_SKIN_TEMPERATURE
try:
    print("Starting FACT_SKIN_TEMPERATURE catchup")
    df = temperature.get_skin_temperature(headers, start_date, end_date)
    db.write_to_sql(df, 'fact_skin_temperature', engine)
    print("FACT_SKIN_TEMPERATURE done")
except Exception as e:
    print(f"FACT_SKIN_TEMPERATURE FAILED: {e}")
finally:
    throttle()

## FACT_FOOD_LOGS
try:
    print("Starting FACT_FOOD_LOGS catchup")
    df = nutrition.get_food_logs_by_date_range(headers, start_date, end_date)
    db.write_to_sql(df, 'fact_food_logs', engine)
    print("FACT_FOOD_LOGS done")
except Exception as e:
    print(f"FACT_FOOD_LOGS FAILED: {e}")
finally:
    throttle()

end_time = datetime.now()
duration = end_time - start_time
hours, remainder = divmod(duration.seconds, 3600)
minutes, seconds = divmod(remainder, 60)

print("-" * 50)
print(f"Backfill complete at: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Total execution time: {hours}h {minutes}m {seconds}s")
print(f"Total API calls made: {TOTAL_EXPECTED_CALLS}")