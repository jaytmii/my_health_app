""""""
import base64
import requests
import urllib.parse
import os
import json
from dotenv import load_dotenv
load_dotenv()
from health_app.fitbit_request_client import FitbitRequest, DEFAULT_RETRY_COUNT
from datetime import datetime
import utils as ut

class FitbitAuthentication:
    """Handler for fitbit authentication"""

    def __init__(self):
        self.client_id = os.getenv("CLIENT_ID")
        self.client_secret = os.getenv("CLIENT_SECRET")
        self.scopes = os.getenv("SCOPES")
        self.redirect_uri = os.getenv("REDIRECT_URI")

    def auth_url(self):
        return "https://www.fitbit.com/oauth2/authorize"
    
    def token_url(self):
        return "https://api.fitbit.com/oauth2/token"
    
    def build_authorize_url(self):
        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "scope": self.scopes,
            "redirect_uri": self.redirect_uri,
            "expires_in": "604800",  # 7 days
        }
        return f"{self.auth_url()}?{urllib.parse.urlencode(params)}"
    
    def get_auth_headers(self):
        basic_auth = base64.b64encode(f"{self.client_id}:{self.client_secret}".encode()).decode()
        headers = {
            "Authorization": f"Basic {basic_auth}",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        return headers
    
    def get_api_headers(self):
        token = self.load_token()
        access_token = token.get("access_token")
        return {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
    
    def exchange_code_for_token(self, code):
        data = {
        "client_id": self.client_id,
        "grant_type": "authorization_code",
        "redirect_uri": self.redirect_uri,
        "code": code}
        r = FitbitRequest(self.token_url(), self.get_auth_headers(), DEFAULT_RETRY_COUNT, "data", data, table_name='authentication',start_date=datetime.now().date(), end_date=datetime.now().date()).post()
        r.raise_for_status()
        return r.json()
    
    def refresh_access_token(self, refresh_token: str):
        data = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }
        r = FitbitRequest(self.token_url(), self.get_auth_headers(), DEFAULT_RETRY_COUNT, "data", data, table_name='authentication',start_date=datetime.now().date(), end_date=datetime.now().date()).post()
        r.raise_for_status()
        return r.json()
    
    def store_auth_tokens(self, token_data):
        """Saving tokens to a local file for refresh access token calls"""
        path = os.path.join(ut.get_safe_path(), "fitbit_token")
        os.makedirs(path, exist_ok=True)  # creates the folder if it doesn't exist
        with open(os.path.join(path, "fitbitTokens.json"), "w", encoding="utf-8") as f:
            json.dump(token_data, f, indent=2)

    def load_token(self):
        path = os.path.join(ut.get_safe_path(), "fitbit_token")
        try:
            with open(os.path.join(path, "fitbitTokens.json"), "r") as f:
                return json.load(f)
        except FileNotFoundError:
            return None
    

