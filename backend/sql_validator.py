import os
import re
from google.cloud import bigquery
from bigq_utils import get_bigquery_client
from config import get_unified_error_message


class BigQuerySQLValidator:
    def __init__(self):
        self.table_columns = {}
        self._load_schema()
    
    def _load_schema(self):
        """Load all BigQuery table schemas dynamically"""
        try:
            client = get_bigquery_client()
            dataset_id = os.getenv('BIGQUERY_DATASET_ID')
            
            # Get all tables in the dataset
            dataset_ref = client.dataset(dataset_id)
            tables = list(client.list_tables(dataset_ref))
            
            # Get columns for each table
            for table in tables:
                table_ref = dataset_ref.table(table.table_id)
                table_obj = client.get_table(table_ref)
                
                self.table_columns[table.table_id] = {
                    'columns': [field.name for field in table_obj.schema],
                    'types': {field.name: field.field_type for field in table_obj.schema}
                }
            
        except Exception as e:
            print(f"Error loading BigQuery schema for validator: {e}")
            self.table_columns = {}

    def fix_bigquery_syntax(self, sql):
        """Fix SQL for BigQuery-specific syntax"""
        if not self.table_columns:
            return sql

        fixed_sql = sql
        
        # Get project and dataset info
        project_id = os.getenv('GOOGLE_CLOUD_PROJECT')
        dataset_id = os.getenv('BIGQUERY_DATASET_ID')
        
        # Fix table references - ensure they use full path with backticks
        for table_name in self.table_columns.keys():
            table_patterns = [
                (rf'\b{re.escape(table_name)}\b(?!\.)', f'`{project_id}.{dataset_id}.{table_name}`'),
                (rf'"{re.escape(table_name)}"', f'`{project_id}.{dataset_id}.{table_name}`'),
                (rf"'{re.escape(table_name)}'", f'`{project_id}.{dataset_id}.{table_name}`'),
            ]
            
            for pattern, replacement in table_patterns:
                fixed_sql = re.sub(pattern, replacement, fixed_sql, flags=re.IGNORECASE)

        # Fix PostgreSQL-style date functions to BigQuery equivalents
        date_function_fixes = [
            (r'CURRENT_DATE(?!\(\))', 'CURRENT_DATE()'),
            (r'CURRENT_DATE\s*-\s*INTERVAL\s+\'(\d+)\s+year\'', r'DATE_SUB(CURRENT_DATE(), INTERVAL \1 YEAR)'),
            (r'CURRENT_DATE\s*-\s*INTERVAL\s+\'(\d+)\s+month\'', r'DATE_SUB(CURRENT_DATE(), INTERVAL \1 MONTH)'),
            (r'CURRENT_DATE\s*-\s*INTERVAL\s+\'(\d+)\s+day\'', r'DATE_SUB(CURRENT_DATE(), INTERVAL \1 DAY)'),
            (r'::date', ''),  
            (r'TO_CHAR\(\s*([^,]+),\s*\'YYYY-MM\'\)', r'FORMAT_DATE("%Y-%m", \1)'),
            (r'TO_CHAR\(\s*([^,]+),\s*\'YYYY\'\)', r'EXTRACT(YEAR FROM \1)'),
            (r'EXTRACT\(\s*MONTH\s+FROM\s+([^)]+)\)', r'EXTRACT(MONTH FROM \1)'),
            (r'EXTRACT\(\s*YEAR\s+FROM\s+([^)]+)\)', r'EXTRACT(YEAR FROM \1)'),
        ]
        
        for pattern, replacement in date_function_fixes:
            fixed_sql = re.sub(pattern, replacement, fixed_sql, flags=re.IGNORECASE)

        # Fix column references - use backticks for columns with spaces
        for table_name, table_info in self.table_columns.items():
            for column_name in table_info['columns']:
                if ' ' in column_name or not column_name.islower():
                    quoted_col = f'`{column_name}`'
                    pattern = rf'\b{re.escape(column_name)}\b(?!`)'
                    fixed_sql = re.sub(pattern, quoted_col, fixed_sql)
                    
                    double_quoted = f'"{column_name}"'
                    if double_quoted in fixed_sql:
                        fixed_sql = fixed_sql.replace(double_quoted, quoted_col)

        # Fix LIMIT clause positioning (BigQuery is stricter)
        limit_pattern = r'(.*)\s+LIMIT\s+(\d+)\s*;?'
        match = re.search(limit_pattern, fixed_sql, re.IGNORECASE | re.DOTALL)
        if match:
            query_part = match.group(1).strip()
            limit_num = match.group(2)
            fixed_sql = f"{query_part} LIMIT {limit_num}"

        return fixed_sql

    def validate_and_fix(self, sql):
        """Validate BigQuery SQL and return fixed version"""
        try:
            fixed_sql = self.fix_bigquery_syntax(sql)
            
            # Test the query with DRY RUN
            client = get_bigquery_client()
            job_config = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
            client.query(fixed_sql, job_config=job_config)
            
            return {
                "sql": fixed_sql, 
                "status": "valid",
                "original": sql,
                "changes_made": fixed_sql != sql
            }

        except Exception as e:
            error_msg = get_unified_error_message()
            suggestions = []
            
            if 'table' in str(e).lower() and 'not found' in str(e).lower():
                suggestions.append("Ensure table references use the format: `project.dataset.table`")
                suggestions.append("Check that the dataset and table names are correct")
            
            if 'column' in str(e).lower() and 'not found' in str(e).lower():
                suggestions.append("Check column names in BigQuery schema")
                suggestions.append("Use backticks for column names with spaces: `Column Name`")
            
            if 'function' in str(e).lower():
                suggestions.append("Use BigQuery Standard SQL functions")
                suggestions.append("For dates: CURRENT_DATE(), DATE_SUB(), DATE_ADD()")
                suggestions.append("For date formatting: FORMAT_DATE() instead of TO_CHAR()")
            
            return {
                "sql": sql,
                "status": "error", 
                "error": error_msg,
                "suggestions": suggestions,
                "original": sql
            }

# Global validator instance
validator = BigQuerySQLValidator()
