import { NQLParser } from './nqlParser';

export interface ChatResponse {
  content: string;
  sql?: string;
}

export class ChatBot {
  private static readonly GREETING_PATTERNS = [
    /^(hi|hello|hey|good morning|good afternoon|good evening)/i,
    /^(what can you do|help|what do you do)/i
  ];

  private static readonly CLARIFICATION_PATTERNS = [
    /^(what|which|how|when|where|why)/i,
    /\?$/
  ];

  static generateResponse(userMessage: string): ChatResponse {
    const message = userMessage.trim();

    // Handle greetings
    if (this.GREETING_PATTERNS.some(pattern => pattern.test(message))) {
      return {
        content: "Hello! I'm your SQL assistant. I can help you convert natural language questions into SQL queries. Try asking me something like:\n\n• \"Show me all users who registered last month\"\n• \"Find the top 10 products by sales\"\n• \"What's the average order value?\"\n\nWhat would you like to know about your data?"
      };
    }

    // Handle help requests
    if (/help|what can you do|capabilities/i.test(message)) {
      return {
        content: "I can help you with various types of data queries:\n\n📊 **Analytics**: Average, sum, count, min, max\n🔍 **Filtering**: Find records by date, status, category\n📈 **Trends**: Time-based analysis and comparisons\n🏆 **Rankings**: Top performers, best sellers\n👥 **Grouping**: Data by segments, categories, regions\n\nJust describe what you want to know in plain English, and I'll generate the SQL query for you!"
      };
    }

    // Handle empty or very short messages
    if (message.length < 5) {
      return {
        content: "Could you please provide more details about what data you're looking for? For example, you could ask about users, orders, products, or any other data you need to analyze."
      };
    }

    // Try to parse as NQL query
    try {
      const sql = NQLParser.convertNQLToSQL(message);
      
      // Check if it's a valid conversion (not an error message)
      if (sql.includes('-- Error:')) {
        return {
          content: "I'm having trouble understanding that query. Could you try rephrasing it? Here are some examples of what I can help with:\n\n• \"Show me users who signed up this week\"\n• \"Count orders by status\"\n• \"Find the highest revenue products\"\n• \"Average customer age by segment\"\n\nWhat specific data are you looking for?"
        };
      }

      // Generate contextual response based on query type
      let responseText = this.generateContextualResponse(message, sql);

      return {
        content: responseText,
        sql: sql
      };
    } catch (error) {
      return {
        content: "I encountered an issue processing your request. Could you try rephrasing your question? I work best with queries like:\n\n• \"Show me all customers from California\"\n• \"Count orders placed today\"\n• \"Find products with price above $100\"\n\nWhat would you like to analyze?"
      };
    }
  }

  private static generateContextualResponse(userMessage: string, sql: string): string {
    const message = userMessage.toLowerCase();

    if (message.includes('count') || message.includes('how many')) {
      return "I'll count those records for you. Here's the SQL query that will give you the total number:";
    }

    if (message.includes('average') || message.includes('avg')) {
      return "I'll calculate the average for you. This query will compute the mean value:";
    }

    if (message.includes('top') || message.includes('best') || message.includes('highest')) {
      return "I'll find the top performers for you. This query will rank and limit the results:";
    }

    if (message.includes('total') || message.includes('sum')) {
      return "I'll calculate the total sum for you. Here's the query to get the aggregate value:";
    }

    if (message.includes('group') || message.includes('by segment') || message.includes('by category')) {
      return "I'll group the data as requested. This query will organize the results by the specified criteria:";
    }

    if (message.includes('last') || message.includes('recent') || message.includes('this month') || message.includes('this year')) {
      return "I'll filter the data for the specified time period. Here's the query with the date constraints:";
    }

    if (message.includes('show') || message.includes('list') || message.includes('find')) {
      return "I'll retrieve that data for you. Here's the query to get the records you're looking for:";
    }

    return "Here's the SQL query for your request:";
  }
}