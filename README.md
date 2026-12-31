# my_health_app

A personal data pipeline that pulled my Fitbit data (sleep, activity, heart rate,
body composition and more) into PostgreSQL for analysis.

**Status:** Retired. It was built on the Fitbit Web API, which has been shut down.
The code is here as a portfolio project.

**Built with:** Python, PostgreSQL, SQLAlchemy, pandas, Flask

- `main.py`: runs the pipeline
- `fitbit_wrapper.py`: calls each Fitbit endpoint and cleans the results
- `fitbit_request_client.py`: sends requests, with retries and logging
- `create_table.sql`: database tables
- `docs/`: column reference and project plan