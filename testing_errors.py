from dotenv import load_dotenv
load_dotenv()
import os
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
from datetime import datetime
import utils as ut
import pandas as pd

# fitbit_auth = FitbitAuthentication()
# auth = fitbit_auth.load_token()

# token = fitbit_auth.refresh_access_token(auth['refresh_token'])
# fitbit_auth.store_auth_tokens(token)
# headers = fitbit_auth.get_api_headers()

engine = PSQLClient()
eng = engine.get_engine()

# # ── instantiate wrappers ──────────────────────────────────────────
# activities = FitbitActivities()
# nutrition = FitbitNutrition()
body = FitbitBody()
# br = FitbitBreathingRate()
# cardio = FitbitCardio()
# o2 = FitbitO2()
# sleep = FitbitSleep()
# temperature = FitbitTemperature()

# SINGLE_CALL_RANGE = ('2025-03-01', '2026-04-12')
# start_date, end_date = SINGLE_CALL_RANGE

# SLEEP_CHUNKS = [
#     ('2025-03-01', '2025-06-08'),
#     ('2025-06-09', '2025-09-16'),
#     ('2025-09-17', '2025-12-25'),
#     ('2025-12-26', '2026-04-04'),
#     ('2026-04-05', '2026-04-12'),
# ]
# NUTRITION_CHUNKS = [
#     ('2025-03-30', '2025-03-30'),
#     ('2025-03-31', '2025-04-29'),
#     ('2025-04-30', '2025-05-29'),
#     ('2025-05-30', '2025-06-28'),
#     ('2025-06-29', '2025-07-28'),
#     ('2025-07-29', '2025-08-27'),
#     ('2025-08-28', '2025-09-26'),
#     ('2025-09-27', '2025-10-26'),
#     ('2025-10-27', '2025-11-25'),
#     ('2025-11-26', '2025-12-25'),
#     ('2025-12-26', '2026-01-24'),
#     ('2026-01-25', '2026-02-23'),
#     ('2026-02-24', '2026-03-25'),
#     ('2026-03-26', '2026-04-12'),
# ]

# NUTRITION_CHUNKS = [
#     ('2025-03-30', '2025-03-30')]


import psycopg2
conn = psycopg2.connect(
    host=os.getenv('DB_HOST'),
    port=os.getenv('DB_PORT'),
    dbname=os.getenv('DB_NAME'),
    user=os.getenv('DB_USER'),
    password=os.getenv('DB_PASSWORD')
)

table_names = [
    'dim_date',
    'fact_active_zones',
    'fact_body_composition',
    'fact_activities_by_type',
    'fact_total_calories',
    'fact_activity_heart_rate_levels',
    'fact_vo2_logs',
    'fact_breathing_rate',
    'fact_o2_stats',
    'fact_activity_logs',
    'fact_sleep_logs',
    'fact_skin_temperature',
    'fact_food_logs'
]

# cursor = conn.cursor()
# for table in table_names:
#     cursor.execute(f"DELETE FROM {table} WHERE DATE = '2026-04-19';", conn)
#     time.sleep(1)
#     print(f"table name: {table}\nResult: {cursor.rowcount}")
conn.commit()
date_range_df = []

for table in table_names:
    df = pd.read_sql(f"SELECT '{table}' AS table_name, MIN(date) AS start_date, MAX(date) AS end_date FROM {table};", conn)
    date_range_df.append(df)
    time.sleep(1)

final_df = pd.concat(date_range_df)
print(final_df)

# df = pd.read_sql(f"SELECT * FROM dim_date LIMIT 0", conn)
# print(df)
# df = pd.read_sql("""
#     SELECT column_name, data_type, character_maximum_length
#     FROM information_schema.columns
#     WHERE table_schema = 'public' AND table_name = 'dim_date'
#     ORDER BY ordinal_position
# """, conn)
# print(df.to_string())
# cursor = conn.cursor()
# cursor.execute("DELETE FROM fact_activity_logs WHERE date = '2026-04-30';")
# conn.commit()
# cursor.close()

# df = pd.read_sql(f"SELECT * FROM fact_total_calories;", conn)
# print(df)
# date_range_df = []

# for table in table_names:
#     df = pd.read_sql(f"SELECT column_name, data_type FROM information_schema.columns WHERE table_name = '{table}' AND column_name = 'date';", conn)
#     date_range_df.append(df)
#     time.sleep(1)

# final_df = pd.concat(date_range_df)
# print(date_range_df)
# final_df.to_csv("Date_ranges.csv")

# df = pd.read_sql(f"SELECT * FROM fact_body_composition;", conn)
# print(df)

# print(datetime.now().date())

# activity_logs = pd.read_sql(f"SELECT * FROM fact_activity_logs;", conn)
# print(activity_logs)
# activity_zones = pd.read_sql(f"SELECT * FROM fact_active_zones;", conn)
# print(activity_zones)
# activity_hr_zones = pd.read_sql(f"SELECT * FROM fact_activity_heart_rate_levels;", conn)
# print(activity_hr_zones)
# activities_by_type = pd.read_sql(f"SELECT * FROM fact_activities_by_type;", conn)
# print(activities_by_type.tail(25))
# import json
# res = body.get_full_body_composition(headers, "2026-03-22", "2026-04-22")
# print(res)

# date_ranges = [
#     ("2025-03-01", "2025-03-31"),
#     ("2025-04-01", "2025-04-30"),
#     ("2025-05-01", "2025-05-31"),
#     ("2025-06-01", "2025-06-30"),
#     ("2025-07-01", "2025-07-31"),
#     ("2025-08-01", "2025-08-31"),
#     ("2025-09-01", "2025-09-30"),
#     ("2025-10-01", "2025-10-31"),
#     ("2025-11-01", "2025-11-30"),
#     ("2025-12-01", "2025-12-31"),
#     ("2026-01-01", "2026-01-31"),
#     ("2026-02-01", "2026-02-28"),
#     ("2026-03-01", "2026-03-31"),
#     ("2026-04-01", "2026-04-21"),
# ]

# dataframes = []
# for start_date, end_date in date_ranges:
#     print(f"Calling {start_date} to {end_date}")
#     df = body.get_full_body_composition(headers, start_date, end_date)
#     if not df.empty:
#         print(f"Succesfully called {start_date} to {end_date}")
#         dataframes.append(df)
#     else:
#         print(f"Calling {start_date} to {end_date} FAILED")
#     time.sleep(2)

# final_df = pd.concat(dataframes)
# print(final_df)

# db.write_to_sql(final_df, 'fact_body_composition', engine)

