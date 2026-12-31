# Unfinished: planned Flask dashboard. This file does not run yet.
from flask import Flask, request, redirect
import pandas as pd
from auth import FitbitAuthentication
import db as db


app = Flask(__name__)

fitbit_auth = FitbitAuthentication()
conn = db.get_engine()


@app.route("/", methods=["GET"])
def login():
    return redirect(fitbit_auth.build_authorize_url())

@app.route("/auth/callback")
def callback():
    """Use this to grab the code query param that is coming in"""
    code = request.args.get("code")
    if not code:
        return f"Query param for code not found - Authentication failed", 400
    
    try:
        tokens = fitbit_auth.exchange_code_for_token(code)
        fitbit_auth.store_auth_tokens(tokens)
        return f"Authorization token succesfully recieved", 200
    except Exception as e:
        return f"Token exchange failure {str(e)}", 500

## Home - Aggregate Summary statistics - Activity, Sleep, Nutrition, Health
@app.route("/api/summary_stats_table", methods=["GET"])
def load_homepage_stats():
    # activity_logs - dailly activity calories, average active heart rate, total active minutes
    # activity_by_type - total steps / distance
    # activity_heart_rate_levels - resting heart rate
    activity_df = pd.read_sql("SELECT * FROM fact_activity_logs;", conn)
    sleep_df = 
    nutrition_df = 
    health_df = 

## Tab 1 APIs
@app.route("/api/activity_logs", methods =["GET"])
def get_activity_logs():
    df = pd.read_sql("SELECT * FROM fact_activity_logs", conn)
    return df.to_json(orient="records"), 200, {"Content-Type": "application/json"}

@app.route("/api/active_zone_minutes", methods =["GET"])

@app.route("/api/heart_rate", methods =["GET"])

@app.route("/api/activity_by_type", methods =["GET"])


## Tab 2 APIs
@app.route("/api/food_logs", method=["GET"])

@app.route("/api/body_composition", methods =["GET"])

## Tab 3 APIs
@app.route("/api/sleep_logs", method =["GET"])

## Tab 4 APIs
@app.route("/api/vo2", method =["GET"])

@app.route("/api/breathing_rate", method =["GET"])

@app.route("/api/o2_stats", method =["GET"])

@app.route("/api/skin_temperature", method =["GET"])


if __name__ == "__main__":
    app.run(port=8000)