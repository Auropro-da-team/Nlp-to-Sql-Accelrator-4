import time
import re
import json
from config import model, get_unified_error_message
from prompt_template import build_gemini_prompt

def extract_sql_from_response(response_text):
    """Extract SQL query from the response text using multiple methods"""
    
    # Method 1: Look for SQL between code blocks
    sql_pattern = r'```sql\s*(.*?)\s*```'
    match = re.search(sql_pattern, response_text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    # Method 2: Look for SQL between regular code blocks
    sql_pattern = r'```\s*(SELECT.*?);?\s*```'
    match = re.search(sql_pattern, response_text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    
    # Method 3: Look for standalone SELECT statements
    sql_pattern = r'(SELECT\s+.*?(?:;|\n\n|\Z))'
    match = re.search(sql_pattern, response_text, re.DOTALL | re.IGNORECASE)
    if match:
        sql = match.group(1).strip()
        # Remove trailing semicolon if present
        if sql.endswith(';'):
            sql = sql[:-1]
        return sql
    
    # Method 4: Look for any line containing SELECT (fallback)
    lines = response_text.split('\n')
    for line in lines:
        if 'select' in line.lower().strip():
            return line.strip()
    
    return None

def generate_response(user_query, context, schema):
    """Generate response and extract SQL if present"""
    prompt = build_gemini_prompt(user_query, context, schema)
    
    try:
        start_time = time.time()
        # response = model.generate_content(contents=prompt, config=types.GenerateContentConfig(thinking_config=types.ThinkingConfig(thinking_budget=0))).text.strip()
        response = model.generate_content(contents=prompt).text.strip()

        end_time = time.time()
        print(f"Response time: {end_time - start_time} seconds")

        # Extract SQL from response
        s_time = time.time()
        sql = extract_sql_from_response(response)
        e_time = time.time()
        print(f"SQL extraction time: {e_time - s_time} seconds")

        if sql:
            print(f"Extracted SQL: {sql}")
        else:
            print("No SQL found in response")
            
        return {
            "response": response,
            
            "sql": sql
        }
    
    except Exception as e:
        print(f"Error generating response: {e}")
        return {
            "response": get_unified_error_message(),
            "sql": None
        }

def classify_intent_and_chart(user_query, result_data):
    """Classify user intent and determine optimal chart type"""
    
    # Intent classification mapping
    intent_patterns = {
        "summary": ["total", "sum", "average", "mean", "count", "how many", "overall"],
        "comparison": ["compare", "vs", "versus", "by category", "by region", "between", "across"],
        "trend": ["over time","weeekly","monthly", "yearly", "trend", "growth", "change", "timeline"],
        "ranking": ["top", "bottom", "best", "worst", "highest", "lowest", "rank"],
        "distribution": ["share", "percentage", "proportion", "breakdown", "split", "composition"],
        "detail": ["show", "list", "details", "information about", "specific"],
        "conversational": ["hello", "hi", "thank", "thanks", "help", "what can you"]
    }
    
    # Determine intent
    query_lower = user_query.lower()
    intent = "detail"  # default
    
    for intent_type, keywords in intent_patterns.items():
        if any(keyword in query_lower for keyword in keywords):
            intent = intent_type
            break
    
    # Chart selection based on intent and data characteristics
    if not result_data:
        return intent, "text_response"
    
    # Analyze data structure
    has_time_column = False
    has_categorical_data = False
    is_single_metric = len(result_data) == 1 and len(result_data[0]) <= 2
    has_multiple_categories = len(result_data) > 1
    
    if isinstance(result_data, list) and result_data and isinstance(result_data[0], dict):
        columns = list(result_data[0].keys())
        time_indicators = ["date", "month", "year", "time", "day", "week"]
        has_time_column = any(any(indicator in col.lower() for indicator in time_indicators) for col in columns)
        has_categorical_data = len(columns) >= 2
    
    # Chart selection logic
    chart_mapping = {
        "comparison": "bar_chart" if has_categorical_data else "column_chart",
        "trend": "line_chart" if has_time_column else "area_chart",
        "distribution": "pie_chart" if has_multiple_categories else "donut_chart",
        "conversational": "text_response"
    }
    
    # Override with intelligent auto-detection
    if has_time_column and intent in ["trend"]:
        chart_type = "line_chart"
    elif has_multiple_categories and intent == "distribution":
        chart_type = "pie_chart"
    else:
        chart_type = chart_mapping.get(intent, "bar_chart")
    
    return intent, chart_type

def summarize_results(user_query, result_rows, context=None):
    """Generate intelligent JSON format output with QuickChart.io URLs"""
    if not result_rows:
        return json.dumps({"INSIGHT": "I couldn't find any data matching your request."})
    
    # Classify intent and determine chart type
    intent, suggested_chart_type = classify_intent_and_chart(user_query, result_rows)
    
    # Format results for AI understanding
    if isinstance(result_rows[0], dict):
        sample_data = result_rows[:10]  # First 10 rows for analysis
        total_rows = len(result_rows)
        columns = list(result_rows[0].keys()) if result_rows else []
        
        data_summary = f"Total results: {total_rows}\n"
        data_summary += f"Columns: {', '.join(columns)}\n"
        data_summary += f"Sample data: {sample_data}"
    else:
        data_summary = str(result_rows)

    # Enhanced prompt for QuickChart.io integration
    prompt = f"""
You are a data analyst. The user asked: "{user_query}"

Data returned:
{data_summary}

**RESPONSE REQUIREMENTS:**

Return ONLY a valid JSON object in one of these formats:

**Format 1 - Summary Only:**
{{
  "INSIGHT": "Detailed analysis summary explaining the data findings"
}}

**Format 2 - Summary with Chart:**
{{
  "INSIGHT": "Detailed analysis summary explaining the data findings",
  "CHART_URL": "https://quickchart.io/chart?c=%7B%22type%22%3A%22chart_type%22%2C%22data%22%3A%7B%22labels%22%3A%5B%22label1%22%2C%22label2%22%5D%2C%22datasets%22%3A%5B%7B%22data%22%3A%5Bvalue1%2Cvalue2%5D%7D%5D%7D%2C%22options%22%3A%7B%22scales%22%3A%7B%22y%22%3A%7B%22ticks%22%3A%7B%22callback%22%3A%22function(value)%7Breturn%20%27%E2%82%B9%27%20%2B%20value.toLocaleString(%27en-IN%27)%3B%7D%22%7D%7D%7D%7D%7D"
}}

**CHART CREATION RULES:**

Create QuickChart.io URLs using this structure:
- Base URL: https://quickchart.io/chart?c=
- Chart config (URL encoded JSON) with proper rupee formatting:

For rupee formatting, use this pattern in your chart URLs:
%22callback%22%3A%22function(value)%7Breturn%20%27%E2%82%B9%27%20%2B%20value.toLocaleString(%27en-IN%27)%3B%7D%22

**Chart Types:**
- "bar" for comparisons
- "line" for trends over time  
- "pie" for proportions/distributions
- "doughnut" for proportions with center space

**When to use charts:**
- Use Format 2 (with chart) for: comparisons, trends, distributions, rankings, multiple data points
- Use Format 1 (summary only) for: greetings, single values, error cases, non-data responses

**Data Rules:**
1. Use actual data from results only
2. Create proper legends and labels for each chart in the CHART_URL
3. Round currency to 2 decimal places
4. Use ₹ symbol for Indian Rupees
5. Create meaningful insights explaining what the data shows. For weekly data: Week 1 = days 1-7, Week 2 = 8-14, etc. from month start

**EXAMPLES:**

Single value response:
{{
  "INSIGHT": "The total sales amount for June 2025 is ₹2,45,000.00, showing strong performance for the month."
}}

Multiple data points response:
{{
  "INSIGHT": "Top 3 selling products in June 2025: Product A (₹50,000), Product B (₹35,000), and Product C (₹25,000). Product A leads by 43% margin.",
  "CHART_URL": "https://quickchart.io/chart?c=%7B%22type%22%3A%22bar%22%2C%22data%22%3A%7B%22labels%22%3A%5B%22Product%20A%22%2C%22Product%20B%22%2C%22Product%20C%22%5D%2C%22datasets%22%3A%5B%7B%22data%22%3A%5B50000%2C35000%2C25000%5D%7D%5D%7D%2C%22options%22%3A%7B%22scales%22%3A%7B%22y%22%3A%7B%22ticks%22%3A%7B%22callback%22%3A%22function(value)%7Breturn%20%27%E2%82%B9%27%20%2B%20value.toLocaleString(%27en-IN%27)%3B%7D%22%7D%7D%7D%7D%7D"
}}

Context: {context.get('last_query', 'None') if context else 'None'}

Respond with ONLY the JSON object:
"""

    try:
        # response = model.generate_content(contents=prompt, config=types.GenerateContentConfig(thinking_config=types.ThinkingConfig(thinking_budget=0))).text.strip()
        response = model.generate_content(contents=prompt).text.strip()

        
        # Clean up response to extract JSON
        response = response.replace('```json', '').replace('```', '').strip()
        
        # Find JSON object boundaries
        json_start = response.find('{')
        json_end = response.rfind('}') + 1
        
        if json_start != -1 and json_end > json_start:
            json_response = response[json_start:json_end]
            
            # Validate and return JSON
            try:
                parsed_json = json.loads(json_response)
                
                # Ensure required INSIGHT field exists
                if "INSIGHT" not in parsed_json:
                    parsed_json["INSIGHT"] = f"Analysis complete. Found {len(result_rows)} records in the dataset."
                
                return json.dumps(parsed_json, ensure_ascii=False)
                
            except json.JSONDecodeError:
                # Create fallback response
                insight_text = extract_insight_from_response(response) or f"Data analysis complete with {len(result_rows)} records found."
                return json.dumps({"INSIGHT": insight_text}, ensure_ascii=False)
        else:
            # No JSON found, create response from text
            insight_text = response if response else f"Found {len(result_rows)} records matching your query."
            return json.dumps({"INSIGHT": insight_text}, ensure_ascii=False)
            
    except Exception as e:
        print(f"Error in summarize_results: {e}")
        return json.dumps({"INSIGHT": get_unified_error_message()}, ensure_ascii=False)

def extract_insight_from_response(response_text):
    """Extract meaningful insight from AI response text"""
    # Remove common prefixes and clean up text
    cleaned = response_text.replace("Based on the data,", "").replace("The results show that", "").strip()
    
    # Take first meaningful sentence
    sentences = cleaned.split('.')
    for sentence in sentences:
        sentence = sentence.strip()
        if len(sentence) > 20 and not sentence.lower().startswith(('the', 'this', 'here')):
            return sentence + '.'
    
    return cleaned if cleaned else None