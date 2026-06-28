# load/bigquery.py
from google.cloud import bigquery
import pandas as pd
import os
from dotenv import load_dotenv

load_dotenv()

PROJECT_ID = "safe-5180b"
DATASET_ID = "safematch_analytics"

def get_client():
    """Créer le client BigQuery"""
    return bigquery.Client(project=PROJECT_ID)

def load_to_bigquery(df, table_name):
    """Charger un DataFrame dans BigQuery"""
    client = get_client()
    table_id = f"{PROJECT_ID}.{DATASET_ID}.{table_name}"

    # Configuration du chargement
    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_TRUNCATE"
    )

    # Chargement
    job = client.load_table_from_dataframe(
        df, table_id, job_config=job_config
    )
    job.result()

    print(f"✅ {table_name} chargé dans BigQuery : {len(df)} lignes")
    return True
