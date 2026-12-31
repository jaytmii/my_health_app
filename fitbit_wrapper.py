import os
import json
import time
from dotenv import load_dotenv
from db import PSQLClient
load_dotenv
import pandas as pd
from health_app.fitbit_request_client import FitbitRequest, DEFAULT_RETRY_COUNT
import utils as ut

class FitbitAPI:
        
    def __init__(self, user_id):
        self.user_id = user_id or os.getenv("FITBIT_USER_ID")

    def v1_base_url(self):
        return f"https://api.fitbit.com/1/user/{self.user_id}"
    
    def v1_2_base_url(self):
        return f"https://api.fitbit.com/1.2/user/{self.user_id}"
    
class FitbitBody(FitbitAPI):

    def __init__(self, user_id=None):
        super().__init__(user_id)

    def body_weight_endpoint(self):
        return f"{self.v1_base_url()}/body/log/weight/"

    def body_fat_endpoint(self):
        return f"{self.v1_base_url()}/body/log/fat/"


    def call_weight_logs(self, headers, start_date, end_date):
        url = f"{self.body_weight_endpoint()}date/{start_date}/{end_date}.json"
        res = FitbitRequest(url, headers, DEFAULT_RETRY_COUNT, table_name='fact_body_composition').get()
        return res.json()

    def clean_weight_logs(self, response):
        log_id = []
        date = []
        weight_lbs = []
        bmi = []
        body_fat_pct = []
        lean_mass_pct = []
        for entry in response.get('weight', []):
            log_id.append(entry.get('logId'))
            date.append(entry.get('date'))
            weight_lbs.append(round(entry.get('weight', 0) * 2.20462, 1))
            bmi.append(entry.get('bmi', None))
            fat = entry.get('fat', None)
            body_fat_pct.append(fat)
            lean_mass_pct.append(round(100 - fat, 2) if fat else 0)
        return pd.DataFrame({
            "DATE": date,
            "LOG_ID": log_id,
            "WEIGHT": weight_lbs,
            "BMI": bmi,
            "BODY_FAT_PCT":body_fat_pct,
            "LEAN_MASS_PCT":lean_mass_pct
        })

    def get_weight_logs(self, headers, start_date, end_date):
        response = self.call_weight_logs(headers, start_date, end_date)
        return self.clean_weight_logs(response)

    def call_body_fat_logs(self, headers, start_date, end_date):
        url = f"{self.body_fat_endpoint()}date/{start_date}/{end_date}.json"
        res = FitbitRequest(url, headers, DEFAULT_RETRY_COUNT, table_name='fact_body_composition').get()
        return res.json()

    def clean_body_fat_logs(self, response):
        log_id = []
        date = []
        body_fat_pct = []
        lean_mass_pct = []
        for entry in response.get('fat', []):
            fat = entry.get('fat', 0)
            log_id.append(entry.get('logId'))
            date.append(entry.get('date'))
            body_fat_pct.append(fat)
            lean_mass_pct.append(round(100 - fat, 2) if fat else 0)
        return pd.DataFrame({
            "DATE": date,
            "LOG_ID": log_id,
            "BODY_FAT_PCT": body_fat_pct,
            "LEAN_MASS_PCT": lean_mass_pct
        })

    def get_body_fat_logs(self, headers, start_date, end_date):
        response = self.call_body_fat_logs(headers, start_date, end_date)
        return self.clean_body_fat_logs(response)

    # --- Combined convenience method ---
    
    def get_full_body_composition(self, headers, start_date, end_date):
        response = self.call_weight_logs(headers, start_date, end_date)
        return self.clean_weight_logs(response).sort_values("DATE").reset_index(drop=True)

class FitbitActivities(FitbitAPI):
    
    def __init__(self, user_id=None):
        super().__init__(user_id)

    def activity_endpoint(self):
        return f"{self.v1_base_url()}/activities/"
    
    def call_active_zone_minutes(self, headers, start_date, end_date):
        url = f"{self.activity_endpoint()}active-zone-minutes/date/{start_date}/{end_date}.json"
        res = FitbitRequest(url, headers, DEFAULT_RETRY_COUNT, table_name='fact_active_zones',
                         start_date=start_date, end_date=end_date).get()
        response = res.json()
        return response
    
    def clean_active_zone_minutes(self, response):
        date = []
        active_zone_min = []
        fat_burn_active_zone_min = []
        cardio_active_zone_min = []
        peak_active_zone_min = []
        for zone in response['activities-active-zone-minutes']:
            date.append(zone.get('dateTime'))
            active_zone_min.append(zone.get('value').get('activeZoneMinutes', 0))
            fat_burn_active_zone_min.append(zone.get('value').get('fatBurnActiveZoneMinutes', 0))
            cardio_active_zone_min.append(zone.get('value').get('cardioActiveZoneMinutes', 0))
            peak_active_zone_min.append(zone.get('value').get('peakActiveZoneMinutes', 0))

        return {
            "DATE":date,
            "ACTIVE_ZONE_MINUTES":active_zone_min,
            "FAT_BURN_ACTIVE_ZONE_MINUTES":fat_burn_active_zone_min,
            "CARDIO_ACTIVE_ZONE_MINUTES":cardio_active_zone_min,
            "PEAK_ACTIVE_ZONE_MINUTES":peak_active_zone_min}

    
    def get_active_zone_minutes(self, headers, start_date, end_date):
        response = self.call_active_zone_minutes(headers, start_date, end_date)
        clean_response = self.clean_active_zone_minutes(response)
        df = pd.DataFrame(clean_response)
        return df
    
    def call_total_calories(self, headers, start_date, end_date):
        url = f"{self.activity_endpoint()}calories/date/{start_date}/{end_date}.json"
        res = FitbitRequest(url, 
                         headers, 
                         DEFAULT_RETRY_COUNT, 
                         table_name='fact_total_calories', 
                         start_date=start_date, 
                         end_date=end_date).get()
        response = res.json()
        return response
    
    def clean_total_calories(self, response, activity):
        date = []
        value = []
        activity_string = f'activities-{activity}'
        for val in response[activity_string]:
            date.append(val.get('dateTime'))
            value.append(val.get('value'))
        return pd.DataFrame({
            "DATE":date,
            "CALORIES_BURNED":value
        })
    
    def get_total_calories(self, headers, start_date, end_date):
        response = self.call_total_calories(headers, start_date, end_date)
        clean_response = self.clean_total_calories(response, "calories")
        return clean_response

    def call_activity_values_by_type(self, headers, activity, start_date, end_date):
        url = f"{self.activity_endpoint()}{activity}/date/{start_date}/{end_date}.json"
        res = FitbitRequest(url, 
                         headers, 
                         DEFAULT_RETRY_COUNT, 
                         table_name='fact_activities_by_type', 
                         start_date=start_date, 
                         end_date=end_date).get()
        response = res.json()
        return response
    
    def clean_activity_values_by_type(self, response, activity):
        date = []
        value = []
        activity_value = []
        activity_string = f'activities-{activity}'
        for val in response[activity_string]:
            date.append(val.get('dateTime'))
            value.append(val.get('value'))
            activity_value.append(activity)
        return {
            "DATE":date,
            "VALUE":value,
            "ACTIVITY":activity_value
        }
    
    def get_activity_values_by_type(self, headers, start_date, end_date):
        activity_resources = [
            "distance",
            "steps"
        ]
        future_dataframe = {
            "DATE":[],
            "VALUE":[],
            "ACTIVITY":[]
        }
        for activity in activity_resources:
            response = self.call_activity_values_by_type(headers, activity, start_date, end_date)
            clean_response = self.clean_activity_values_by_type(response, activity)
            future_dataframe["DATE"].extend(clean_response.get("DATE")) 
            future_dataframe["VALUE"].extend(clean_response.get("VALUE")) 
            future_dataframe["ACTIVITY"].extend(clean_response.get("ACTIVITY"))
        
        df = pd.DataFrame(future_dataframe)
        return df
        

    def call_heart_rate_activities(self, headers, start_date, end_date):
        url = f"{self.activity_endpoint()}heart/date/{start_date}/{end_date}.json"
        res = FitbitRequest(url, 
                         headers, 
                         DEFAULT_RETRY_COUNT, 
                         table_name='fact_activity_heart_rate_levels', start_date=start_date, end_date=end_date).get()
        response = res.json()
        return response
        
    def clean_heart_rate_activities(self, response):
        date = []
        resting_heart_rate = []
        heart_rate_zone = []
        heart_rate_zone_calories_out = []
        for heart_data in response['activities-heart']:
            heart_rate_zones = heart_data.get('value').get('heartRateZones')
            for zone_name in heart_rate_zones:
                date.append(heart_data.get('dateTime'))
                resting_heart_rate.append(heart_data.get('value').get('restingHeartRate'))
                heart_rate_zone.append(zone_name.get('name'))
                heart_rate_zone_calories_out.append(zone_name.get('caloriesOut'))
        return {
            "DATE":date,
            "RESTING_HEART_RATE":resting_heart_rate,
            "HEART_RATE_ZONE":heart_rate_zone,
            "HEART_RATE_ZONE_CALORIES_OUT":heart_rate_zone_calories_out
        }
    
    def get_heart_rate_activities(self, headers, start_date, end_date):
        response = self.call_heart_rate_activities(headers, start_date, end_date)
        clean_response = self.clean_heart_rate_activities(response)
        return pd.DataFrame(clean_response)
    
    def call_activities_logs(self, headers, start_date):
        url = f"{self.activity_endpoint()}list.json?offset=0&limit=100&afterDate={start_date}&sort=asc"
        res = FitbitRequest(url, 
                         headers, 
                         DEFAULT_RETRY_COUNT, 
                         table_name='fact_activity_logs',start_date=start_date, end_date=start_date).get()
        response = res.json()
        return response
    
    def clean_activities_logs(self, response):
        log_id = []
        log_type = []
        date = []
        activity_name = []
        calories = []
        distance = []
        average_heart_rate = []
        duration_ms = []
        sedentary_minutes = []
        lightly_minutes = []
        fairly_minutes = []
        very_minutes = []
        activities = response.get('activities', [])
        for data in activities:
            log_id.append(data.get('logId'))
            log_type.append(data.get('logType'))
            date.append(ut.timestamp_to_date(data.get('startTime')))
            activity_name.append(data.get('activityName', 'no name found'))
            calories.append(data.get('calories', 0))
            distance.append(data.get('distance', 0))
            average_heart_rate.append(data.get('averageHeartRate', 0))
            duration_ms.append(data.get('duration', 0))
            for activity_level in data['activityLevel']:
                if activity_level.get('name') == 'sedentary':
                    sedentary_minutes.append(activity_level.get('minutes'))
                if activity_level.get('name') == 'lightly':
                    lightly_minutes.append(activity_level.get('minutes'))
                if activity_level.get('name') == 'fairly':
                    fairly_minutes.append(activity_level.get('minutes'))
                if activity_level.get('name') == 'very':
                    very_minutes.append(activity_level.get('minutes'))


        return pd.DataFrame({
            "DATE":date,
            "LOG_ID":log_id,
            "LOG_TYPE":log_type,
            "ACTIVITY_NAME":activity_name,
            "CALORIES":calories,
            "DISTANCE":distance,
            "AVERAGE_HEART_RATE":average_heart_rate,
            "DURATION_MS":duration_ms,
            "DURATION_MINUTES":[
                minutes / 60000 if minutes > 0 else 0
                for minutes in duration_ms
            ],
            "SEDENTARY_MINUTES":sedentary_minutes,
            "LIGHT_MINUTES":lightly_minutes,
            "FAIR_MINUTES":fairly_minutes,
            "VERY_ACTIVE_MINUTES":very_minutes
        })

    def get_activities_log(self, headers, start_date):
        response = self.call_activities_logs(headers, start_date)
        offset = 0
        df = self.clean_activities_logs(response)
        dataframes = []
        dataframes.append(df)
        if response.get('pagination').get('next') == '':
            return dataframes[0]
        else:
            while response.get('pagination').get('next') != '':
                offset += 100
                url = f"{self.activity_endpoint()}list.json?offset={offset}&limit=100&afterDate={start_date}&sort=asc"
                response =  FitbitRequest(url, 
                         headers, 
                         DEFAULT_RETRY_COUNT, 
                         table_name='fact_activity_logs',start_date=start_date, end_date=start_date).get().json()
                df1 = self.clean_activities_logs(response)
                dataframes.append(df1)
            return pd.concat(dataframes)


class FitbitSleep(FitbitAPI):
    
    def __init__(self, user_id=None):
        super().__init__(user_id)

    def sleep_endpoint(self):
        return f"{self.v1_2_base_url()}/sleep/"
    
    def call_sleep_logs(self, headers, start_date, end_date):
        url = f"{self.sleep_endpoint()}date/{start_date}/{end_date}.json"
        res = FitbitRequest(url, 
                         headers, 
                         DEFAULT_RETRY_COUNT, 
                         table_name='fact_sleep_logs',  
                         start_date=start_date, 
                         end_date=end_date).get()
        response = res.json()
        return response
    
    def clean_sleep_logs(self, response):
        date = []
        duration_ms = []
        duration_minutes = []
        efficiency = []
        sleep_start_time = []
        sleep_end_time = []
        minutes_to_fall_asleep = []
        minutes_asleep = []

        deep_sleep_stage_minutes = []
        deep_sleep_stage_occurrences = []
        deep_sleep_stage_minutes_thirty_day_average = []

        light_sleep_stage_minutes = []
        light_sleep_stage_occurrences = []
        light_sleep_stage_minutes_thirty_day_average = []

        rem_sleep_stage_minutes = []
        rem_sleep_stage_occurrences = []
        rem_sleep_stage_minutes_thirty_day_average = []

        wake_sleep_stage_minutes = []
        wake_sleep_stage_occurrences = []
        wake_sleep_stage_minutes_thirty_day_average = []
        log_id = []

        for sleep in response['sleep']:
            date.append(sleep.get('dateOfSleep'))
            sleep_start_time.append(sleep.get('startTime'))
            sleep_end_time.append(sleep.get('endTime'))
            duration_ms.append(sleep.get('duration', 0))
            if sleep.get('duration') > 0:
                duration_minutes.append(sleep.get('duration')/60000)
            else:
                duration_minutes.append(0)
            efficiency.append(sleep.get('efficiency', 0))
            minutes_to_fall_asleep.append(sleep.get('minutesToFallAsleep'))
            minutes_asleep.append(sleep.get('minutesAsleep'))
            log_id.append(sleep.get('logId'))
            stage = sleep['levels']['summary']
            deep_sleep_stage_occurrences.append(stage.get('deep', {}).get('count', 0))
            deep_sleep_stage_minutes.append(stage.get('deep', {}).get('minutes', 0))
            deep_sleep_stage_minutes_thirty_day_average.append(stage.get('deep', {}).get('thirtyDayAvgMinutes', 0))

            light_sleep_stage_occurrences.append(stage.get('light', {}).get('count', 0))
            light_sleep_stage_minutes.append(stage.get('light', {}).get('minutes', 0))
            light_sleep_stage_minutes_thirty_day_average.append(stage.get('light', {}).get('thirtyDayAvgMinutes', 0))

            rem_sleep_stage_occurrences.append(stage.get('rem', {}).get('count', 0))
            rem_sleep_stage_minutes.append(stage.get('rem', {}).get('minutes', 0))
            rem_sleep_stage_minutes_thirty_day_average.append(stage.get('rem', {}).get('thirtyDayAvgMinutes', 0))

            wake_sleep_stage_occurrences.append(stage.get('wake', {}).get('count', 0))
            wake_sleep_stage_minutes.append(stage.get('wake', {}).get('minutes', 0))
            wake_sleep_stage_minutes_thirty_day_average.append(stage.get('wake', {}).get('thirtyDayAvgMinutes', 0))

                
        return pd.DataFrame({
            "DATE":date,
            "SLEEP_LOG_ID":log_id,
            "SLEEP_DURATION_MS":duration_ms,
            "SLEEP_DURATION_MINUTES":duration_minutes,
            "SLEEP_DURATION_EFFICIENCY":efficiency,
            "SLEEP_START_TIME":sleep_start_time,
            "SLEEP_END_TIME":sleep_end_time,
            "MINUTES_TO_FALL_ASLEEP":minutes_to_fall_asleep,
            "TOTAL_MINUTES_ASLEEP":minutes_asleep,
            "DEEP_SLEEP_MINUTES":deep_sleep_stage_minutes,
            "DEEP_SLEEP_STAGE_OCCURRENCES":deep_sleep_stage_occurrences,
            "DEEP_SLEEP_STAGE_MINUTES_THIRTY_DAY_AVERAGE":deep_sleep_stage_minutes_thirty_day_average,
            "LIGHT_SLEEP_STAGE_MINUTES":light_sleep_stage_minutes,
            "LIGHT_SLEEP_STAGE_OCCURRENCES":light_sleep_stage_occurrences,
            "LIGHT_SLEEP_STAGE_MINUTES_THIRTY_DAY_AVERAGE":light_sleep_stage_minutes_thirty_day_average,
            "REM_SLEEP_STAGE_MINUTES": rem_sleep_stage_minutes,
            "REM_SLEEP_STAGE_OCCURRENCES":rem_sleep_stage_occurrences,
            "REM_SLEEP_STAGE_MINUTES_THIRTY_DAY_AVERAGE":rem_sleep_stage_minutes_thirty_day_average,
            "WAKE_SLEEP_STAGE_MINUTES":wake_sleep_stage_minutes,
            "WAKE_SLEEP_STAGE_OCCURRENCES":wake_sleep_stage_occurrences,
            "WAKE_SLEEP_STAGE_MINUTES_THIRTY_DAY_AVERAGE":wake_sleep_stage_minutes_thirty_day_average
        })
    
    def get_sleep_logs(self, headers, start_date, end_date):
        response = self.call_sleep_logs(headers, start_date, end_date)
        clean_response = self.clean_sleep_logs(response)
        return clean_response

class FitbitCardio(FitbitAPI):
    
    def __init__(self, user_id=None):
        super().__init__(user_id)

    def cardio_endpoint(self):
        return f"{self.v1_base_url()}/cardioscore/"

    def call_vo2_max(self, headers, start_date, end_date):
        url = f"{self.cardio_endpoint()}date/{start_date}/{end_date}.json"
        res = FitbitRequest(url, 
                         headers, 
                         DEFAULT_RETRY_COUNT, 
                         table_name='fact_vo2_logs',
                         start_date=start_date, 
                         end_date=end_date).get()
        response = res.json()
        return response

    def clean_vo2_max_log(self, response):
        date = []
        vo2_max_low = []
        vo2_max_high = []
        for score in response['cardioScore']:
            date.append(score.get('dateTime'))
            vo2_max_low.append(score.get('value').get('vo2Max').split("-")[0])
            vo2_max_high.append(score.get('value').get('vo2Max').split("-")[1])

        return pd.DataFrame({
            "DATE":date,
            "VO2_MAX_LOW":vo2_max_low,
            "VO2_MAX_HIGH":vo2_max_high
        })
    
    def get_vo2_max_log(self, headers, start_date, end_date):
        response = self.call_vo2_max(headers, start_date, end_date)
        clean_response = self.clean_vo2_max_log(response)
        return clean_response


class FitbitBreathingRate(FitbitAPI):

    def __init__(self, user_id=None):
        super().__init__(user_id)

    def breathing_rate_endpoint(self):
        return f"{self.v1_base_url()}/br/"
    
    def call_breathing_rate(self, headers, start_date, end_date):
        url = f"{self.breathing_rate_endpoint()}date/{start_date}/{end_date}.json"
        res = FitbitRequest(url, 
                         headers, 
                         DEFAULT_RETRY_COUNT, 
                         table_name='fact_breathing_rate', 
                         start_date=start_date, 
                         end_date=end_date).get()
        response = res.json()
        return response
    
    def clean_breathing_rate(self, response):
        breathing_rate = []
        date = []
        for data in response['br']:
            breathing_rate.append(data.get('value').get('breathingRate', 0))
            date.append(data.get('dateTime'))

        return pd.DataFrame({
            "DATE":date,
            "BREATHING_RATE":breathing_rate
        })
    
    def get_breathing_rate(self, headers, start_date, end_date):
        response = self.call_breathing_rate(headers, start_date, end_date)
        clean_response = self.clean_breathing_rate(response)
        return clean_response


class FitbitTemperature(FitbitAPI):
    
    def __init__(self, user_id=None):
        super().__init__(user_id)

    def temperature_endpoint(self):
        return f"{self.v1_base_url()}/temp/skin/"
    
    def call_skin_temperature(self, headers, start_date, end_date):
        url = f"{self.temperature_endpoint()}date/{start_date}/{end_date}.json"
        res = FitbitRequest(url, headers, DEFAULT_RETRY_COUNT, table_name='fact_skin_temperature',start_date=start_date, end_date=end_date).get()
        response = res.json()
        return response
    
    def clean_skin_temperature(self, response):
        date = []
        skin_temperature = []
        log_type = []
        for temperature in response['tempSkin']:
            date.append(temperature.get('dateTime'))
            skin_temperature.append(temperature.get('value').get('nightlyRelative', 0))
            log_type.append(temperature.get('logType'))
    
        return pd.DataFrame({
            "DATE":date,
            "SKIN_TEMPERATURE":skin_temperature,
            "LOG_TYPE":log_type
        })

    def get_skin_temperature(self, headers, start_date, end_date):
        response = self.call_skin_temperature(headers, start_date, end_date)
        clean_response = self.clean_skin_temperature(response)
        return clean_response

class FitbitO2(FitbitAPI):
    
    def __init__(self, user_id=None):
        super().__init__(user_id)

    def o2_endpoint(self):
        return f"{self.v1_base_url()}/spo2/"
    
    def call_o2_stats(self, headers, start_date, end_date):
        url = f"{self.o2_endpoint()}date/{start_date}/{end_date}.json"
        res = FitbitRequest(url, headers, DEFAULT_RETRY_COUNT, table_name='fact_o2_stats',start_date=start_date, end_date=end_date).get()
        response = res.json()
        return response
    
    def clean_o2_stats(self, response):
        date = []
        average_o2 = []
        min_o2 = []
        max_o2 = []
        for stats in response:
            date.append(stats.get('dateTime'))
            average_o2.append(stats.get('value').get('avg', 0))
            min_o2.append(stats.get('value').get('min', 0))
            max_o2.append(stats.get('value').get('max', 0))

        return pd.DataFrame({
            "DATE":date,
            "MIN_O2":min_o2,
            "AVERAGE_O2":average_o2,
            "MAX_O2":max_o2
        })
    
    def get_o2_stats(self, headers, start_date, end_date):
        response = self.call_o2_stats(headers, start_date, end_date)
        clean_response = self.clean_o2_stats(response)
        return clean_response

class FitbitNutrition(FitbitAPI):
    
    def __init__(self, user_id=None):
        super().__init__(user_id)


    def nutrition_food_endpoint(self):
        return f"{self.v1_base_url()}/foods/log/"
    
    def nutrition_water_endpoint(self):
        return f"{self.v1_base_url()}/foods/log/water/"
    
    def call_food_log(self, headers, date):
        url = f"{self.nutrition_food_endpoint()}date/{date}.json"
        res = FitbitRequest(url, headers, DEFAULT_RETRY_COUNT, table_name='fact_food_logs', start_date=date, end_date=date).get()
        response = res.json()
        return response
    
    def clean_food_logs(self, response):
        date = []
        log_id = []
        food_name = []
        food_brand = []
        serving_quantity = []
        serving_measurement = []
        calories = []
        carbs = []
        fat = []
        fiber = []
        protein = []
        sodium = []
        for food in response['foods']:
            date.append(food.get('logDate'))
            log_id.append(food.get('logId'))
            logged_food = food['loggedFood']
            serving_quantity.append(logged_food.get('amount', 0))
            serving_measurement.append(logged_food.get('unit').get('name'))
            food_name.append(logged_food.get('name'))
            food_brand.append(logged_food.get('brand'))
            nutritional_values = food.get('nutritionalValues')
            calories.append(nutritional_values.get('calories', 0))
            carbs.append(nutritional_values.get('carbs',0))
            fat.append(nutritional_values.get('fat', 0))
            fiber.append(nutritional_values.get('fiber', 0))
            protein.append(nutritional_values.get('protein', 0))
            sodium.append(nutritional_values.get('sodium', 0))
        return pd.DataFrame({
            "DATE": date,
            "LOG_ID": log_id,
            "FOOD_NAME": food_name,
            "FOOD_BRAND": food_brand,
            "SERVING_QUANTITY": serving_quantity,
            "SERVING_MEASUREMENT": serving_measurement,
            "CALORIES": calories,
            "CARBS_G": carbs,
            "FATS_G": fat,
            "FIBER_G": fiber,
            "PROTEIN_G": protein,
            "SODIUM_MG": sodium
            })
    
    def get_food_log(self, headers, date):
        response = self.call_food_log(headers, date)
        clean_response = self.clean_food_logs(response)
        return clean_response
    
    def get_food_logs_by_date_range(self, headers, start_date, end_date):
        date_range = ut.date_range(start_date, end_date)
        logs = []
        total_calls = 150
        for i, date in enumerate(date_range):
            print(f"Started call: {i} for {date}")
            response = self.get_food_log(headers, date)
            print(f"Dataframe Shape: {response.shape}")
            if response is not None and not response.empty:
                logs.append(response)
            print(f"Completed call: {i} for {date}")
            total_calls-=1
            print(f"Total calls left in this hour: {total_calls}")
            time.sleep(1)
        return pd.concat(logs)
    
    def call_water_log(self, headers, date):
        url = f"{self.nutrition_food_endpoint()}water/date/{date}.json"
        res = FitbitRequest(url, headers, DEFAULT_RETRY_COUNT).get()
        response = res.json()
        return response
    
    def clean_water_log(self, response, date):
        log_id = []
        water_amount_ml = []
        for water in response['water']:
            log_id.append(water.get('logId'))
            water_amount_ml.append(water.get('amount'))

        water_amount_oz = [ml / 29.5735 for ml in water_amount_ml]

        return pd.DataFrame({
            "DATE":date,
            "LOG_ID":log_id,
            "WATER_AMOUNT_ML":water_amount_ml,
            "WATER_AMOUNT_OZ":water_amount_oz
        })
    
    def get_water_log(self, headers, date):
        response = self.call_water_log(headers, date)
        clean_response = self.clean_water_log(response, date)
        return clean_response
        
    def get_water_logs_by_date_range(self, headers, start_date, end_date):
        date_range = ut.date_range(start_date, end_date)
        logs = []
        total_calls = 150
        for i,date in enumerate(date_range):
            print(f"Started call: {i} for {date}")
            response = self.get_water_log(headers, date)
            if response is not None and not response.empty:
                logs.append(response)

            print(f"Completed call: {i} for {date}")
            total_calls-=1
            print(f"Total calls left in this hour: {total_calls}")
            time.sleep(1)
        return pd.concat(logs)
