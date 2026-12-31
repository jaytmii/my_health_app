from sqlalchemy import create_engine, text
import os
import utils as ut
import json
from dotenv import load_dotenv
from datetime import datetime
load_dotenv()
import psycopg2

class PSQLClient:
    def __init__(self):
        self.host = os.getenv("DB_HOST")
        self.port = os.getenv("DB_PORT")
        self.database = os.getenv("DB_NAME")
        self.user = os.getenv("DB_USER")
        self.password = os.getenv("DB_PASSWORD")

    def get_connection(self):
        return psycopg2.connect(
            host=self.host,
            port=self.port,
            database=self.database,
            user=self.user,
            password=self.password
        )

    def get_engine(self):
        db_url = (
            f"postgresql+psycopg2://{self.user}:{self.password}"
            f"@{self.host}:{self.port}/{self.database}"
        )
        return create_engine(db_url, pool_pre_ping=True)

def write_to_sql(df, table_name, engine):
    if df is None or df.empty:
        raise Exception(f"{table_name}: dataframe is empty or None")
    df.columns = df.columns.str.lower()
    rows_written = df.to_sql(table_name, con=engine, if_exists='append', index=False)
    columns = list(df.columns)
    export_path = ut.get_safe_path('run_logs')
    logging_sql_write_result(table_name, rows_written, columns, export_path)


def logging_sql_write_result(table_name, rows_written, columns, export_path = 'run_logs'):
    logs = {
        'timestamp':datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'table_name':table_name,
        'columns':columns,
        'rows_written':rows_written
    }
    filename = f"{export_path}/{table_name}/sql_log_{datetime.now().strftime('%Y%m%d')}.json"
    with open(filename, 'w') as f:
        json.dump(logs, f, indent=4, default=str)
    print(f"Log written to {filename}")

