from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural language query")

class SQLValidationInfo(BaseModel):
    status: str
    original_sql: Optional[str] = None
    fixed_sql: Optional[str] = None
    error: Optional[str] = None
    suggestions: Optional[List[str]] = None
    changes_made: Optional[bool] = None

class ChatResponse(BaseModel):
    insight: str
    chart_url:str
    sql: Optional[str] = None
    rows: Optional[List[Dict[str, Any]]] = None
    row_count: Optional[int] = None
    error: Optional[str] = None
    validation_info: Optional[SQLValidationInfo] = None
    success: bool = True

# class SchemaResponse(BaseModel):
#     schema: str
#     status: str
#     tables_count: Optional[int] = None

# class HealthResponse(BaseModel):
#     status: str
#     message: str
#     database_connected: bool
#     schema_loaded: bool

class ContextResponse(BaseModel):
    context: Dict[str, Any]
    status: str

class ClearContextResponse(BaseModel):
    message: str
    status: str