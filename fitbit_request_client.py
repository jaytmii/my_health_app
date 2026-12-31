"""Fitbit API requests: retries temporary failures and logs the result of every call."""
import json
from datetime import datetime
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

import utils as ut

DEFAULT_RETRY_COUNT = 5
TIMEOUT_SECONDS = 60
TEMPORARY_ERRORS = (429, 500, 502, 503, 504)


def _session(attempts):
    """A requests session that waits longer after each temporary failure."""
    retry = Retry(
        total=max(attempts - 1, 0),
        backoff_factor=2,
        status_forcelist=TEMPORARY_ERRORS,
        allowed_methods=None,  # retry POST as well as GET
        raise_on_status=False,
        respect_retry_after_header=False,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


class FitbitRequest:
    """One Fitbit API request. Call get() or post() to send it."""

    def __init__(self, url, headers, attempts=DEFAULT_RETRY_COUNT, body_type=None, body=None,
                 *, table_name="unknown", start_date=None, end_date=None):
        self.url = url
        self.headers = headers
        self.attempts = attempts
        self.body = {body_type: body} if body_type else {}  # e.g. {"data": {...}}
        self.log_info = {
            "table_name": table_name,
            "start_date": str(start_date),
            "end_date": str(end_date),
        }

    def get(self):
        return self._send("GET")

    def post(self):
        return self._send("POST")

    def _send(self, method):
        with _session(self.attempts) as session:
            response = session.request(
                method, self.url, headers=self.headers, timeout=TIMEOUT_SECONDS, **self.body
            )
        self._log(method, response)
        response.raise_for_status()
        return response

    def _log(self, method, response):
        now = datetime.now()
        folder = Path(ut.get_safe_path("run_logs")) / self.log_info["table_name"]
        folder.mkdir(parents=True, exist_ok=True)
        entry = {
            "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
            "method": method,
            "status": response.status_code,
            "retries": len(response.raw.retries.history) if response.raw.retries else 0,
            **self.log_info,
        }
        log_file = folder / f"api_log_{now:%Y%m%d}.json"
        log_file.write_text(json.dumps(entry, indent=4), encoding="utf-8")