chat_context = {
    "last_query": "",
    "filters": {},
    "results": {},
    "conversation_history": []
}

def update_context(query, filters=None, results=None):
    """Enhanced context update with better data storage"""
    chat_context["last_query"] = query
    if filters:
        chat_context["filters"].update(filters)
    if results:
        # Store structured information about results
        chat_context["results"] = {
            "data": results[:10] if results else [],  # Store first 10 rows
            "total_count": len(results) if results else 0,
            "columns": list(results[0].keys()) if results and isinstance(results[0], dict) else [],
            "query_type": determine_query_type(query)
        }
    
    # Add to conversation history
    chat_context["conversation_history"].append({
        "query": query,
        "timestamp": None,  
        "result_count": len(results) if results else 0
    })
    
    # Keep only last 5 conversations for context
    if len(chat_context["conversation_history"]) > 5:
        chat_context["conversation_history"] = chat_context["conversation_history"][-5:]

def determine_query_type(query):
    """Determine the type of query for better context handling"""
    query_lower = query.lower()
    if any(word in query_lower for word in ["customer", "customers"]):
        return "customer_query"
    elif any(word in query_lower for word in ["sale", "sales"]):
        return "sale_query"
    elif any(word in query_lower for word in ["order", "orders"]):
        return "order_query"
    elif any(word in query_lower for word in ["tax", "taxes"]):
        return "tax_query"
    else:
        return "general_query"

def get_context():
    return chat_context

def get_last_customers():
    """Get customer names from the last query if it was a customer query"""
    if (chat_context.get("results") and 
        chat_context["results"].get("query_type") == "customer_query"):
        data = chat_context["results"]["data"]
        # Try to find customer names in various column formats
        for row in data:
            if isinstance(row, dict):
                for key, value in row.items():
                    if "customer" in key.lower() or "name" in key.lower():
                        return [r[key] for r in data if key in r]
    return []

def is_followup_query(query):
    """Check if this is a follow-up query"""
    followup_indicators = ["those", "them", "these", "among", "from those", "top", "best", "worst"]
    return any(indicator in query.lower() for indicator in followup_indicators)

def clear_context():
    """Clear conversation context"""
    global chat_context
    chat_context = {
        "last_query": "",
        "filters": {},
        "results": {},
        "conversation_history": []
    }
