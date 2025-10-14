import os
import logging
from dotenv import load_dotenv
import google.generativeai

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configure Gemini AI
google.generativeai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = google.generativeai.GenerativeModel("gemini-2.0-flash-lite")

# ==================== UNIFIED ERROR HANDLING ====================

def get_unified_error_message():
    """Return a single unified error message for all error cases"""
    return "Sorry, something went wrong while processing your request."