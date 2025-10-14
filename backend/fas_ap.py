import json
import time
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from config import logger, get_unified_error_message
from bigq_utils import test_connection, execute_sql
from schema_loader import get_schema_prompt
from history import get_context, update_context, clear_context
from sql_generator import generate_response, summarize_results
from sql_validator import validator
from api_models import *


# Initialize FastAPI app
app = FastAPI(
    title="NLP-to-BigQuery Chatbot API",
    description="Convert natural language queries to BigQuery SQL and execute them using Gemini AI",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variable to store schema
schema = None

# Startup event
@app.on_event("startup")
async def startup_event():
    global schema
    logger.info("Starting NLP-to-BigQuery Chatbot API...")
    
    # Test BigQuery connection first
    if not test_connection():
        logger.error("BigQuery connection failed!")
        schema = None
        return
    
    try:
        schema = get_schema_prompt()
        logger.info("BigQuery schema loaded successfully")
        logger.info(f"Schema preview: {schema[:300]}...")
        
        # Initialize SQL validator
        logger.info("SQL validator initialized")
        
    except Exception as e:
        logger.error(f"Error during startup: {e}")
        schema = None

# Health check endpoint
# @app.get("/health", response_model=HealthResponse)
# async def health_check():
#     db_connected = test_connection()
#     schema_loaded = schema is not None
    
#     status = "healthy" if (db_connected and schema_loaded) else "unhealthy"
    
#     if not db_connected:
#         message = "BigQuery connection failed"
#     elif not schema_loaded:
#         message = "Schema not loaded"
#     else:
#         message = "NLP-to-BigQuery Chatbot API is running perfectly"
    
#     return HealthResponse(
#         status=status,
#         message=message,
#         database_connected=db_connected,
#         schema_loaded=schema_loaded
#     )

# # Get schema endpoint
# @app.get("/schema", response_model=SchemaResponse)
# async def get_schema():
#     if schema is None:
#         raise HTTPException(
#             status_code=500,
#             detail="BigQuery schema not loaded. Check BigQuery connection and restart the API."
#         )
    
#     # Count tables in schema
#     table_count = schema.count("TABLE:")
    
#     return SchemaResponse(
#         schema=schema,
#         status="loaded",
#         tables_count=table_count
#     )

# Main chat endpoint
# Updated Pydantic Models
class ValidationInfo(BaseModel):
    status: str
    original_sql: Optional[str] = None
    fixed_sql: Optional[str] = None
    error: Optional[str] = None
    suggestions: Optional[List[str]] = None
    changes_made: Optional[bool] = None

class ChatResponse(BaseModel):
    insight: str
    chart_url: str
    sql: Optional[str] = None
    rows: Optional[List[Dict[str, Any]]] = None
    row_count: Optional[int] = None
    error: Optional[str] = None
    validation_info: Optional[ValidationInfo] = None
    success: bool = True

# Updated chat endpoint
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if schema is None:
        raise HTTPException(
            status_code=500,
            detail="BigQuery schema not loaded. Please check BigQuery connection and restart the API."
        )
    
    user_query = request.query.strip()
    
    if not user_query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    # Handle exit commands
    if user_query.lower() in ['exit', 'quit', 'goodbye']:
        return ChatResponse(
            insight="Goodbye! 👋 Thanks for using the NLP-to-BigQuery Chatbot!",
            chart_url="",
            success=True
        )
    
    try:
        # Get conversation context
        context = get_context()
        logger.info(f"Processing query: {user_query}")
        logger.info(f"Current context: {context.get('last_query', 'None')}")
        
        # Generate response using Gemini AI
        s_time = time.time()
        result = generate_response(user_query, context, schema)
        e_time = time.time()
        logger.error(f"Query Generation time: {e_time - s_time} seconds")

        # Parse the AI result
        if isinstance(result, dict):
            response = result.get("response", "")
            sql = result.get("sql", "")
        else:
            response = result
            sql = None
        
        # Initialize response variables
        rows = []
        insight_text = ""
        chart_url = ""
        error = None
        validation_info = None
        row_count = 0
        success = True
        
        # Process SQL if generated
        if sql and sql.strip():
            logger.info(f"Generated SQL: {sql}")
            
            # Validate SQL using validator
            validation_result = validator.validate_and_fix(sql)
            
            validation_info = ValidationInfo(
                status=validation_result["status"],
                original_sql=validation_result.get("original"),
                fixed_sql=validation_result.get("sql"),
                error=validation_result.get("error"),
                suggestions=validation_result.get("suggestions", []),
                changes_made=validation_result.get("changes_made", False)
            )
            
            final_sql = validation_result["sql"]
            
            if validation_result["status"] == "valid":
                if validation_result.get("changes_made"):
                    logger.info(f"Auto-fixed SQL: {final_sql}")
                
                # Execute the BigQuery SQL
                db_result = execute_sql(final_sql)
            else:
                logger.warning(f"SQL Validation Error: {validation_result['error']}")
                if validation_result.get('suggestions'):
                    for suggestion in validation_result['suggestions']:
                        logger.info(f"Suggestion: {suggestion}")
                
                # Try to execute original SQL anyway (fallback)
                logger.info("Trying to execute original SQL anyway...")
                db_result = execute_sql(sql)
                final_sql = sql
            start_time = time.time()
            db_result = execute_sql(sql)
            end_time = time.time()
            logger.error(f"SQL Execution time: {end_time - start_time} seconds")
            # Process BigQuery results
            if "error" in db_result:
                error = db_result["error"]
                logger.error(f"BigQuery Error: {error}")
                insight_text = get_unified_error_message()
                success = False
                validation_info.status = "error"
            else:
                rows = db_result.get("rows", [])
                row_count = len(rows)
                
                if not rows:
                    insight_text = "I couldn't find any records matching your request."
                    logger.info("No data found for this query")
                else:
                    logger.info(f"Found {row_count} result(s)")
                    
                    # Generate natural language summary with chart
                    try:
                        st_time = time.time()
                        summary = summarize_results(user_query, rows, context)
                        ed_time = time.time()
                        logger.error(f"Summary Generation time: {ed_time - st_time} seconds")
                        # Parse the JSON response to extract insight and chart_url
                        try:
                            summary_json = json.loads(summary)
                            insight_text = summary_json.get('INSIGHT', f'Found {row_count} records matching your query.')
                            chart_url = summary_json.get('CHART_URL', '')
                        except json.JSONDecodeError:
                            insight_text = summary if summary else f'Found {row_count} records matching your query.'
                            chart_url = ""
                        
                        logger.info("Generated summary successfully")
                    except Exception as e:
                        error = f"Error generating summary: {str(e)}"
                        insight_text = get_unified_error_message()
                        chart_url = ""
                        logger.error(f"Error generating summary: {e}")
                        success = False
            
            # Update context with current results
            update_context(user_query, results=rows if rows else None)
            
            return ChatResponse(
                insight=insight_text,
                chart_url=chart_url,
                sql=final_sql,
                rows=rows,
                row_count=row_count,
                error=error,
                validation_info=validation_info,
                success=success
            )
        else:
            # No SQL generated - provide the natural response
            # Extract insight from the natural response
            try:
                # Try to parse as JSON first
                response_json = json.loads(response)
                insight_text = response_json.get('INSIGHT', response)
                chart_url = response_json.get('CHART_URL', '')
            except json.JSONDecodeError:
                # If not JSON, use the response directly
                insight_text = response
                chart_url = ""
            
            logger.info("No SQL generated, providing natural language response")
            
            return ChatResponse(
                insight=insight_text,
                chart_url=chart_url,
                sql=None,
                rows=[],
                row_count=0,
                error=None,
                validation_info=None,
                success=True
            )
        
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return ChatResponse(
            insight=get_unified_error_message(),
            chart_url="",
            sql=None,
            rows=[],
            row_count=0,
            error=str(e),
            validation_info=None,
            success=False
        )

# Get conversation context endpoint
@app.get("/context", response_model=ContextResponse)
async def get_conversation_context():
    try:
        context = get_context()
        return ContextResponse(
            context=context,
            status="retrieved"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving context: {get_unified_error_message()}"
        )

# Clear conversation context endpoint
@app.post("/context/clear", response_model=ClearContextResponse)
async def clear_conversation_context():
    try:
        clear_context()
        return ClearContextResponse(
            message="Conversation context cleared successfully",
            status="cleared"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error clearing context: {get_unified_error_message()}"
        )

# Test BigQuery connection endpoint
@app.get("/database/test")
async def test_database_connection():
    try:
        connected = test_connection()
        return {
            "connected": connected,
            "message": "BigQuery connection successful" if connected else "BigQuery connection failed",
            "status": "success" if connected else "error"
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error testing BigQuery connection: {get_unified_error_message()}"
        )

# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "Welcome to NLP-to-BigQuery Chatbot API powered by Google Gemini",
        "description": "Convert natural language to BigQuery SQL queries and get intelligent responses",
        "version": "1.0.0",
        "endpoints": {
            # "health": "/health - Check API and BigQuery status",
            # "schema": "/schema - View BigQuery schema",
            "chat": "/chat - Main chatbot endpoint",
            "context": "/context - Get conversation context",
            "clear_context": "/context/clear - Clear conversation context",
            "test_db": "/database/test - Test BigQuery connection",
            "docs": "/docs - Interactive API documentation"
        }
    }
