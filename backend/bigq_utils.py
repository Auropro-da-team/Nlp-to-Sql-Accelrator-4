import os
import json
import pandas as pd
from google.cloud import bigquery
from google.oauth2 import service_account
from config import get_unified_error_message

def get_bigquery_client():
    """Get BigQuery client with proper authentication"""
    # Method 1: Using service account JSON file
    credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    if credentials_path and os.path.exists(credentials_path):
        credentials = service_account.Credentials.from_service_account_file(credentials_path)
        client = bigquery.Client(credentials=credentials, project=credentials.project_id)
        return client
    
    # Method 2: Using service account JSON string from environment
    credentials_json = os.getenv('GOOGLE_CREDENTIALS_JSON')
    if credentials_json:
        credentials_info = json.loads(credentials_json)
        credentials = service_account.Credentials.from_service_account_info(credentials_info)
        client = bigquery.Client(credentials=credentials, project=credentials_info['project_id'])
        return client
    
    # Method 3: Default authentication (if running on Google Cloud)
    project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
    if project_id:
        client = bigquery.Client(project=project_id)
        return client
    
    raise ValueError("BigQuery credentials not found. Set GOOGLE_APPLICATION_CREDENTIALS or GOOGLE_CREDENTIALS_JSON")

def execute_sql(sql):
    """Execute BigQuery SQL and return results with unified error handling"""
    try:
        client = get_bigquery_client()
        
        # Clean up the SQL query
        sql = sql.strip()
        if sql.endswith(';'):
            sql = sql[:-1]
        
        print(f"Executing BigQuery SQL: {sql}")
        
        # Execute query
        query_job = client.query(sql)
        results = query_job.result()  # Wait for job to complete
        
        # Convert results to list of dictionaries
        result_rows = []
        
        for row in results:
            # Convert BigQuery Row to dict
            row_dict = {}
            for field in results.schema:
                field_name = field.name
                row_dict[field_name] = row.get(field_name)
            result_rows.append(row_dict)
        
        print(f"Query returned {len(result_rows)} rows")
        
        return {"rows": result_rows}
        
    except Exception as e:
        error_msg = get_unified_error_message()
        print(f"BigQuery error: {str(e)}")
        return {"error": error_msg}

def test_connection():
    """Test BigQuery connection with unified error handling"""
    try:
        client = get_bigquery_client()
        
        # Try a simple query to test connection
        query = "SELECT 1 as test"
        query_job = client.query(query)
        results = query_job.result()
        
        print(f"BigQuery connection successful to project: {client.project}")
        return True
        
    except Exception as e:
        print(f"BigQuery connection failed: {e}")
        return False

def load_csv_to_bigquery(file_path, table_id, dataset_id=None):
    """Load CSV file to BigQuery table"""
    try:
        client = get_bigquery_client()
        
        if not dataset_id:
            dataset_id = os.getenv('BIGQUERY_DATASET_ID')
        
        # Read CSV with encoding handling
        try:
            df = pd.read_csv(file_path, encoding="utf-8")
        except UnicodeDecodeError:
            print(f"UTF-8 failed for {os.path.basename(file_path)}, retrying with latin1...")
            df = pd.read_csv(file_path, encoding="latin1")
        
        # Create full table reference
        project_id = client.project
        full_table_id = f"{project_id}.{dataset_id}.{table_id}"
        
        # Configure load job
        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.CSV,
            skip_leading_rows=1,  # Skip header row
            autodetect=True,  # Auto-detect schema
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,  # Replace table
        )
        
        # Upload to BigQuery
        job = client.load_table_from_dataframe(df, full_table_id, job_config=job_config)
        job.result()  # Wait for job to complete
        
        print(f"Successfully loaded {len(df)} rows to {full_table_id}")
        return True
        
    except Exception as e:
        print(f"Error loading {file_path} to BigQuery: {e}")
        return False