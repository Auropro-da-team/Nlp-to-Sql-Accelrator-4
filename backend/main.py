import json
import time
from schema_loader import get_schema_prompt
from history import get_context, update_context
from sql_generator import generate_response, summarize_results
from sql_validator import validator
from bigq_utils import execute_sql
from config import get_unified_error_message

def run_cli():
    """Run the command-line interface"""
    print("Hi! Welcome to the NLP-to-SQL BigQuery chatbot!")
    print("How can I assist you today?")
    print("Type 'exit' to quit.\n")

    # Initialize
    try:
        schema = get_schema_prompt()
        print("BigQuery Schema Loaded:")
        print(schema[:500] + "...")  # Show first 500 chars
        print("-" * 50)
    except Exception as e:
        print(f"Error loading schema: {e}")
        return

    while True:
        user_query = input("\nYou: ")
        if user_query.lower() in ['exit', 'quit']:
            print("Goodbye! 👋")
            break

        if not user_query.strip():
            continue

        try:
            context = get_context()
            result = generate_response(user_query, context, schema)

            # Unpack result
            if isinstance(result, dict):
                response = result.get("response", "")
                sql = result.get("sql", "")
            else:
                response = result
                sql = None 

            # SQL pipeline
            if sql and sql.strip():
                # Validate SQL first
                validation_result = validator.validate_and_fix(sql)
                if validation_result["status"] == "valid":
                    final_sql = validation_result["sql"]
                    if final_sql != sql:
                        print(f"Auto-fixed SQL: {final_sql}")
                    db_result = execute_sql(final_sql)
                else:
                    print(f"SQL Validation Error: {validation_result['error']}")
                    if validation_result.get('suggestions'):
                        for suggestion in validation_result['suggestions']:
                            print(f"Suggestion: {suggestion}")
                    print("Trying to execute original SQL anyway...")
                    db_result = execute_sql(sql)

                # SQL execution result
                if "error" in db_result:
                    print(f"BigQuery Error: {db_result['error']}")
                    print("Chatbot:", get_unified_error_message())
                    rows = []
                else:
                    rows = db_result.get("rows", [])
                    if not rows:
                        print("No data found for this query.")
                        print("Chatbot: I couldn't find any records matching your request.")
                    else:
                        # Generate summary with chart intelligence
                        try:
                            s_time = time.time()
                            summary = summarize_results(user_query, rows, context)
                            e_time = time.time()
                            print(f"Summary generation time: {e_time - s_time} seconds")
                            # Parse JSON response for CLI display
                            try:
                                summary_json = json.loads(summary)
                                print(f"Chatbot: {summary_json.get('INSIGHT', summary)}")
                                if 'CHART_URL' in summary_json:
                                    print(f"Chart: {summary_json['CHART_URL']}")
                            except:
                                print(f"Chatbot: {summary}")
                        except Exception as e:
                            print(f"Error generating summary: {e}")
                            print(f"Chatbot: I found {len(rows)} result(s) but couldn't generate a summary.")
            else:
                # No SQL generated - provide the model's natural response
                print("Chatbot:", response)
                rows = None

            # Update context for follow-ups
            update_context(user_query, results=rows)

        except Exception as e:
            print(f"Unexpected error: {e}")
            print("Chatbot:", get_unified_error_message())
