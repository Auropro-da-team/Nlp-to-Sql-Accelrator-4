import os
from bigq_utils import get_bigquery_client
from config import get_unified_error_message

def get_schema_prompt():
    """Generate comprehensive schema information for BigQuery with unified error handling"""
    try:
        client = get_bigquery_client()
        dataset_id = os.getenv('BIGQUERY_DATASET_ID')
        project_id = client.project
        
        # Get all tables in the dataset
        dataset_ref = client.dataset(dataset_id)
        tables = list(client.list_tables(dataset_ref))
        
        schema_info = "BIGQUERY DATABASE SCHEMA INFORMATION:\n"
        schema_info += "=" * 60 + "\n\n"
        schema_info += f"Project: {project_id}\n"
        schema_info += f"Dataset: {dataset_id}\n\n"
        
        for table in tables:
            table_ref = dataset_ref.table(table.table_id)
            table_obj = client.get_table(table_ref)
            
            schema_info += f"TABLE: {table.table_id}\n"
            schema_info += "-" * 40 + "\n"
            
            # Get column information
            schema_info += "Columns:\n"
            for field in table_obj.schema:
                # BigQuery field types
                field_type = field.field_type
                mode = f" ({field.mode})" if field.mode != 'NULLABLE' else ""
                
                schema_info += f"  • {field.name} -> {field_type}{mode}\n"
                if field.description:
                    schema_info += f"    Description: {field.description}\n"
            
            # Get sample data
            schema_info += "\nSample Data:\n"
            try:
                # Use LIMIT for BigQuery
                sample_query = f"""
                SELECT * FROM `{project_id}.{dataset_id}.{table.table_id}` 
                LIMIT 3
                """
                
                query_job = client.query(sample_query)
                sample_rows = list(query_job.result())
                
                if sample_rows:
                    for i, row in enumerate(sample_rows):
                        schema_info += f"  Row {i+1}: "
                        row_data = []
                        for field in table_obj.schema:
                            value = row.get(field.name)
                            # Truncate long values
                            str_value = str(value) if value is not None else "NULL"
                            if len(str_value) > 30:
                                str_value = str_value[:30] + "..."
                            row_data.append(f"{field.name}={str_value}")
                        schema_info += ", ".join(row_data) + "\n"
                else:
                    schema_info += "  No data found\n"
                    
            except Exception as e:
                schema_info += f"  Error getting sample: {str(e)}\n"
            
            schema_info += "\n"
        
        # Add BigQuery-specific SQL formatting rules
        schema_info += "IMPORTANT BIGQUERY SQL FORMATTING RULES:\n"
        schema_info += "=" * 40 + "\n"
        schema_info += "1. Use backticks for table references: `project.dataset.table`\n"
        schema_info += "2. Column names with spaces use backticks: `Column Name`\n"
        schema_info += "3. String values use single quotes: 'value'\n"
        schema_info += "4. Use BigQuery functions: CURRENT_DATE(), DATE_SUB(), etc.\n"
        schema_info += "5. For date operations: DATE(column_name) or CAST(column_name AS DATE)\n"
        schema_info += f"6. Always reference tables as: `{project_id}.{dataset_id}.table_name`\n\n"
        
        return schema_info
        
    except Exception as e:
        error_msg = f"Schema unavailable: {get_unified_error_message()}"
        print(f"Error loading BigQuery schema: {str(e)}")
        return error_msg

def get_table_info(table_name):
    """Get detailed info for a specific BigQuery table"""
    try:
        client = get_bigquery_client()
        dataset_id = os.getenv('BIGQUERY_DATASET_ID')
        
        table_ref = client.dataset(dataset_id).table(table_name)
        table = client.get_table(table_ref)
        
        columns = [(field.name, field.field_type) for field in table.schema]
        return columns
        
    except Exception as e:
        print(f"Error getting table info for {table_name}: {e}")
        return []
