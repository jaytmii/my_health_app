# Fitbit PSQL Schema Reference

---

## Dimensional Model Logic

The model is a **constellation schema** — multiple fact tables all sharing a single dimension table. Each fact table stores health measurements captured from the Fitbit API. `DIM_DATE` is the shared dimension table; its `DATE` column is the Primary Key that every fact table references via a Foreign Key on its own `DATE` column.

- **Dimension table** (`DIM_DATE`): holds descriptive calendar context. No measurements. Every fact table joins to it on `DATE` to unlock week, month, year, and weekend slicing in queries.
- **Fact tables** (`FACT_*`): hold the actual recorded health measurements from the Fitbit API. Each row represents one observation (a day, a session, or a logged item).
- **Primary Key (PK)**: the column that uniquely identifies every row in a table. No two rows can share the same PK value.
- **Foreign Key (FK)**: a column that stores a copy of another table's PK, creating an enforced link between the two tables. PSQL will reject any fact row whose `DATE` value does not already exist in `DIM_DATE`.

---

## Constellation Schema Visual

```
                        ┌─────────────────┐
                        │    DIM_DATE      │
                        │  ─────────────  │
                        │  DATE (PK)       │
                        └────────┬────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         │                       │                       │
         │ Activities            │ Sleep & Biometrics    │ Nutrition
         │                       │                       │
  ┌──────┴──────┐         ┌──────┴──────┐         ┌──────┴──────┐
  │ FACT_ACTIVE │         │ FACT_SLEEP  │         │ FACT_FOOD   │
  │ _ZONES      │         │ _LOGS       │         │ _LOGS       │
  └─────────────┘         └─────────────┘         └─────────────┘
  ┌─────────────┐         ┌─────────────┐         ┌─────────────┐
  │ FACT_       │         │ FACT_VO2    │         │ FACT_WATER  │
  │ ACTIVITIES_ │         │ _LOGS       │         │ _LOGS       │
  │ BY_TYPE     │         └─────────────┘         └─────────────┘
  └─────────────┘         ┌─────────────┐         ┌─────────────┐
  ┌─────────────┐         │ FACT_       │         │ FACT_BODY_  │
  │ FACT_TOTAL  │         │ BREATHING   │         │ COMPOSITION │
  │ _CALORIES   │         │ _RATE       │         └─────────────┘
  └─────────────┘         └─────────────┘
  ┌─────────────┐         ┌─────────────┐
  │ FACT_       │         │ FACT_SKIN   │
  │ ACTIVITY_   │         │ _TEMPERATURE│
  │ HEART_RATE  │         └─────────────┘
  │ _LEVELS     │         ┌─────────────┐
  └─────────────┘         │ FACT_O2     │
  ┌─────────────┐         │ _STATS      │
  │ FACT_       │         └─────────────┘
  │ ACTIVITY_   │
  │ LOGS        │
  └─────────────┘
```

All `DATE` columns in every `FACT_*` table are Foreign Keys → `DIM_DATE.DATE`.

---

## Date Table

### DIM_DATE

Shared dimension table. Populated once (seeded for a multi-year range) before any fact data is loaded. Every fact table joins here on `DATE` to access calendar attributes without storing them redundantly.

```sql
CREATE TABLE dim_date (
    date            DATE        PRIMARY KEY,
    day_of_week     SMALLINT,
    day_name        VARCHAR(10),
    week_of_year    SMALLINT,
    month           SMALLINT,
    month_name      VARCHAR(10),
    quarter         SMALLINT,
    year            SMALLINT,
    is_weekend      BOOLEAN
);
CREATE INDEX idx_dim_date_year_month ON dim_date (year, month);
```

| Column | Description |
|---|---|
| `DATE` **(PK)** | Calendar date in `YYYY-MM-DD` format. Unique per row. Primary Key. |
| `DAY_OF_WEEK` | Integer day of the week. 0 = Monday, 6 = Sunday. |
| `DAY_NAME` | Full day name as a string (e.g. `Monday`). |
| `WEEK_OF_YEAR` | ISO week number within the year (1–53). |
| `MONTH` | Integer month number (1–12). |
| `MONTH_NAME` | Full month name as a string (e.g. `January`). |
| `QUARTER` | Calendar quarter (1–4). |
| `YEAR` | Four-digit calendar year (e.g. `2026`). |
| `IS_WEEKEND` | Boolean. `TRUE` if Saturday or Sunday, `FALSE` otherwise. |

---

## Activity Tables

### FACT_ACTIVE_ZONES

```python
get_active_zone_minutes(headers, start_date, end_date)
```

One row per day. Records how many minutes the user spent in each heart rate activity zone. All zone columns are independent — a day can have minutes in multiple zones simultaneously.

| Column | Description |
|---|---|
| `DATE` **(PK, FK → DIM_DATE)** | The calendar date the zone minutes were recorded. |
| `ACTIVE_ZONE_MINUTES` | Total active zone minutes for the day across all zones. |
| `FAT_BURN_ACTIVE_ZONE_MINUTES` | Minutes spent in the fat burn heart rate zone. |
| `CARDIO_ACTIVE_ZONE_MINUTES` | Minutes spent in the cardio heart rate zone. |
| `PEAK_ACTIVE_ZONE_MINUTES` | Minutes spent in the peak (maximum effort) heart rate zone. |
| `CREATED_AT` | Timestamp when the row was inserted. Defaults to `NOW()`. |

---

### FACT_ACTIVITIES_BY_TYPE

```python
get_activity_values_by_type(headers, start_date, end_date)
```

One row per date per activity type (`steps`, `distance`). The composite PK is `(DATE, ACTIVITY)` because each day produces two rows — one for steps and one for distance.

| Column | Description |
|---|---|
| `DATE` **(PK, FK → DIM_DATE)** | The calendar date the activity was recorded. |
| `VALUE` | The recorded value for the activity type on that date. |
| `ACTIVITY` **(PK)** | The activity type. One of: `steps`, `distance`. |
| `CREATED_AT` | Timestamp when the row was inserted. Defaults to `NOW()`. |

---

### FACT_TOTAL_CALORIES

```python
get_total_calories(headers, start_date, end_date)
```

One row per day. Records total calories burned across all activity for the day as reported by the Fitbit daily activity time series endpoint.

| Column | Description |
|---|---|
| `DATE` **(PK, FK → DIM_DATE)** | The calendar date the calories were recorded. |
| `CALORIES_BURNED` | Total calories burned for the day including BMR and activity. |
| `CREATED_AT` | Timestamp when the row was inserted. Defaults to `NOW()`. |

---

### FACT_ACTIVITY_HEART_RATE_LEVELS

```python
get_heart_rate_activities(headers, start_date, end_date)
```

One row per date per heart rate zone. The composite PK is `(DATE, HEART_RATE_ZONE)` because the API returns four zone rows per day (Out of Range, Fat Burn, Cardio, Peak).

| Column | Description |
|---|---|
| `DATE` **(PK, FK → DIM_DATE)** | The calendar date the heart rate data was recorded. |
| `RESTING_HEART_RATE` | The user's resting heart rate for the day in BPM. Repeated across all zone rows for that date. |
| `HEART_RATE_ZONE` **(PK)** | The heart rate zone name. One of: `Out of Range`, `Fat Burn`, `Cardio`, `Peak`. |
| `HEART_RATE_ZONE_CALORIES_OUT` | Calories burned while the user was in this specific heart rate zone. |
| `CREATED_AT` | Timestamp when the row was inserted. Defaults to `NOW()`. |

---

### FACT_ACTIVITY_LOGS

```python
get_activities_log(headers, start_date)
```

One row per logged exercise session. Multiple sessions can exist on the same date (e.g. a morning run and an afternoon walk). `LOG_ID` is the natural PK sourced from Fitbit's own identifier.

| Column | Description |
|---|---|
| `DATE` **(FK → DIM_DATE)** | The calendar date the exercise session took place. |
| `LOG_ID` **(PK)** | Fitbit's unique identifier for this exercise session. |
| `LOG_TYPE` | How the session was recorded. One of: `tracker`, `manual`, `auto_detected`. |
| `ACTIVITY_NAME` | The name of the activity as labelled by Fitbit (e.g. `Run`, `Walk`, `Bike`). |
| `CALORIES` | Total calories burned during the session. |
| `DISTANCE` | Distance covered during the session in the user's preferred unit. |
| `AVERAGE_HEART_RATE` | Average heart rate in BPM across the session duration. |
| `DURATION_MS` | Total session duration in milliseconds as returned by the API. |
| `DURATION_MINUTES` | Session duration converted to minutes (`DURATION_MS / 60000`). |
| `SEDENTARY_MINUTES` | Minutes within the session classified as sedentary activity level. |
| `LIGHT_MINUTES` | Minutes within the session classified as light activity level. |
| `FAIR_MINUTES` | Minutes within the session classified as fairly active activity level. |
| `VERY_ACTIVE_MINUTES` | Minutes within the session classified as very active activity level. |
| `CREATED_AT` | Timestamp when the row was inserted. Defaults to `NOW()`. |

---

## Sleep & Biometrics Tables

### FACT_SLEEP_LOGS

```python
get_sleep_logs(headers, start_date, end_date)
```

One row per sleep session. Naps produce a second row on the same date. `SLEEP_LOG_ID` is the natural PK sourced from Fitbit's own identifier. The thirty-day average columns are calculated and returned directly by the Fitbit API, not computed locally.

| Column | Description |
|---|---|
| `DATE` **(FK → DIM_DATE)** | The calendar date the sleep session was recorded against. |
| `SLEEP_LOG_ID` **(PK)** | Fitbit's unique identifier for this sleep session. |
| `SLEEP_DURATION_MS` | Total sleep session duration in milliseconds as returned by the API. |
| `SLEEP_DURATION_MINUTES` | Sleep session duration converted to minutes (`SLEEP_DURATION_MS / 60000`). |
| `SLEEP_DURATION_EFFICIENCY` | Sleep efficiency score (0–100). Ratio of time asleep to total time in bed. |
| `SLEEP_START_TIME` | Timestamp when the sleep session began. |
| `SLEEP_END_TIME` | Timestamp when the sleep session ended. |
| `MINUTES_TO_FALL_ASLEEP` | Number of minutes from getting into bed to falling asleep. |
| `TOTAL_MINUTES_ASLEEP` | Total minutes the user was classified as asleep during the session. |
| `DEEP_SLEEP_MINUTES` | Minutes spent in deep sleep during the session. |
| `DEEP_SLEEP_STAGE_OCCURRENCES` | Number of times the user entered the deep sleep stage. |
| `DEEP_SLEEP_STAGE_MINUTES_THIRTY_DAY_AVERAGE` | Rolling 30-day average of deep sleep minutes as returned by Fitbit. |
| `LIGHT_SLEEP_STAGE_MINUTES` | Minutes spent in light sleep during the session. |
| `LIGHT_SLEEP_STAGE_OCCURRENCES` | Number of times the user entered the light sleep stage. |
| `LIGHT_SLEEP_STAGE_MINUTES_THIRTY_DAY_AVERAGE` | Rolling 30-day average of light sleep minutes as returned by Fitbit. |
| `REM_SLEEP_STAGE_MINUTES` | Minutes spent in REM sleep during the session. |
| `REM_SLEEP_STAGE_OCCURRENCES` | Number of times the user entered the REM sleep stage. |
| `REM_SLEEP_STAGE_MINUTES_THIRTY_DAY_AVERAGE` | Rolling 30-day average of REM sleep minutes as returned by Fitbit. |
| `WAKE_SLEEP_STAGE_MINUTES` | Minutes the user was awake during the sleep session (after initially falling asleep). |
| `WAKE_SLEEP_STAGE_OCCURRENCES` | Number of times the user woke up during the session. |
| `WAKE_SLEEP_STAGE_MINUTES_THIRTY_DAY_AVERAGE` | Rolling 30-day average of wake minutes during sleep as returned by Fitbit. |
| `CREATED_AT` | Timestamp when the row was inserted. Defaults to `NOW()`. |

---

### FACT_VO2_LOGS

```python
get_vo2_max_log(headers, start_date, end_date)
```

One row per day. VO2 Max (Cardio Fitness Score) is Fitbit's estimate of the maximum rate at which the user's heart, lungs, and muscles can use oxygen during exercise. Returned as a range when no GPS run data is available, or a single value when GPS is used — both cases are covered by the two columns.

| Column | Description |
|---|---|
| `DATE` **(PK, FK → DIM_DATE)** | The calendar date the VO2 Max estimate was recorded. |
| `VO2_MAX_LOW` | Lower bound of the VO2 Max range in ml/kg/min. Equal to `VO2_MAX_HIGH` when a single GPS value is returned. |
| `VO2_MAX_HIGH` | Upper bound of the VO2 Max range in ml/kg/min. Equal to `VO2_MAX_LOW` when a single GPS value is returned. |
| `CREATED_AT` | Timestamp when the row was inserted. Defaults to `NOW()`. |

---

### FACT_BREATHING_RATE

```python
get_breathing_rate(headers, start_date, end_date)
```

One row per day. Breathing rate is measured during the user's main sleep period (the longest uninterrupted sleep on a given date). Will be absent for dates with no qualifying sleep session (minimum 3 hours).

| Column | Description |
|---|---|
| `DATE` **(PK, FK → DIM_DATE)** | The calendar date the breathing rate measurement was recorded against. |
| `BREATHING_RATE` | Average breaths per minute recorded during the main sleep period. |
| `CREATED_AT` | Timestamp when the row was inserted. Defaults to `NOW()`. |

---

### FACT_SKIN_TEMPERATURE

```python
get_skin_temperature(headers, start_date, end_date)
```

One row per day. Skin temperature is measured during the user's main sleep period and expressed as a nightly relative deviation from the user's personal baseline. A value of `0.0` means the reading matched the baseline exactly. **Note: the API has a hard 30-day maximum date range per request — requests exceeding this will return a 400 error.**

| Column | Description |
|---|---|
| `DATE` **(PK, FK → DIM_DATE)** | The calendar date the skin temperature reading was recorded against. |
| `SKIN_TEMPERATURE` | Nightly relative skin temperature deviation from the user's personal baseline in degrees Celsius. |
| `LOG_TYPE` | The sensor source that captured the reading as returned by the API (e.g. `other_sensors`). |
| `CREATED_AT` | Timestamp when the row was inserted. Defaults to `NOW()`. |

---

### FACT_O2_STATS

```python
get_o2_stats(headers, start_date, end_date)
```

One row per day. Blood oxygen saturation (SpO2) is measured during the user's main sleep period. Requires at least 3 hours of qualifying sleep to be recorded. Data reflects the sleep period that may have begun the night before the recorded date.

| Column | Description |
|---|---|
| `DATE` **(PK, FK → DIM_DATE)** | The calendar date the SpO2 measurement was recorded against. |
| `MIN_O2` | Minimum blood oxygen saturation percentage recorded during the sleep period. |
| `AVERAGE_O2` | Average blood oxygen saturation percentage across the sleep period. |
| `MAX_O2` | Maximum blood oxygen saturation percentage recorded during the sleep period. |
| `CREATED_AT` | Timestamp when the row was inserted. Defaults to `NOW()`. |

---

## Nutrition Tables

### FACT_FOOD_LOGS

```python
get_food_logs_by_date_range(headers, start_date, end_date)
```

One row per food item logged. Multiple food items per meal and multiple meals per day are normal. `LOG_ID` is the natural PK sourced from Fitbit's own identifier. **Note: the underlying API only supports one day per call — the wrapper iterates daily with a 1-second sleep between calls to respect the rate limit.**

| Column | Description |
|---|---|
| `DATE` **(FK → DIM_DATE)** | The calendar date the food item was logged. |
| `LOG_ID` **(PK)** | Fitbit's unique identifier for this individual food log entry. |
| `FOOD_NAME` | The name of the food item as stored in Fitbit's food database or entered by the user. |
| `FOOD_BRAND` | The brand name of the food item if available. Null for generic or unbranded items. |
| `SERVING_QUANTITY` | The quantity of the serving logged (e.g. `2` for two servings). |
| `SERVING_MEASUREMENT` | The unit of the serving measurement (e.g. `cup`, `oz`, `gram`). |
| `CALORIES` | Total calories for the logged serving quantity. |
| `CARBS_G` | Total carbohydrates in grams for the logged serving. |
| `FATS_G` | Total fats in grams for the logged serving. |
| `FIBER_G` | Total dietary fiber in grams for the logged serving. |
| `PROTEIN_G` | Total protein in grams for the logged serving. |
| `SODIUM_MG` | Total sodium in milligrams for the logged serving. |
| `CREATED_AT` | Timestamp when the row was inserted. Defaults to `NOW()`. |

---

### FACT_WATER_LOGS

```python
get_water_logs_by_date_range(headers, start_date, end_date)
```

**Status: created but never loaded.** The table is part of the schema, but the pipeline does not write to it.

Designed to hold one row per water log entry. A user may log multiple water entries per day. `LOG_ID` is the natural PK sourced from Fitbit's own identifier. **Note: the underlying API only supports one day per call — the wrapper iterates daily with a 1-second sleep between calls to respect the rate limit.**

| Column | Description |
|---|---|
| `DATE` **(FK → DIM_DATE)** | The calendar date the water entry was logged. |
| `LOG_ID` **(PK)** | Fitbit's unique identifier for this individual water log entry. |
| `WATER_AMOUNT_ML` | Volume of water logged in millilitres as returned by the API. |
| `WATER_AMOUNT_OZ` | Volume of water logged converted to fluid ounces (`WATER_AMOUNT_ML / 29.5735`). |
| `CREATED_AT` | Timestamp when the row was inserted. Defaults to `NOW()`. |

---

### FACT_BODY_COMPOSITION

One row per body composition log entry. `LOG_ID` is the PK. This is the only fact table without a `CREATED_AT` column.

| Column | Description |
|---|---|
| `DATE` **(FK → DIM_DATE)** | The calendar date the entry was logged. |
| `LOG_ID` **(PK)** | Unique identifier for this body composition log entry. |
| `WEIGHT` | Body weight for the entry. |
| `BMI` | Body mass index for the entry. |
| `BODY_FAT_PCT` | Body fat as a percentage. |
| `LEAN_MASS_PCT` | Lean mass as a percentage. |
