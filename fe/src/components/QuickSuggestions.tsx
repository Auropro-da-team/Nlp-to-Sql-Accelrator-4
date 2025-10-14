import React from 'react';
import { Zap } from 'lucide-react';

interface QuickSuggestionsProps {
  onSuggestionClick: (suggestion: string) => void;
  isVisible: boolean;
}

const suggestions = [
  "Show me all users who registered this month",
  "Find the top 10 customers by total orders",
  "What's the average order value?",
  "Count active users by country",
  "Show revenue trends for the last 6 months",
  "Find products with low inventory",
  "List customers who haven't ordered in 90 days",
  "Show me the best selling products this year"
];

export function QuickSuggestions({ onSuggestionClick, isVisible }: QuickSuggestionsProps) {
  if (!isVisible) return null;

  return (
    <div className="mb-6">
      <div className="flex items-center gap-2 mb-3">
        <Zap className="w-4 h-4 text-yellow-500" />
        <span className="text-sm font-medium text-gray-600">Quick suggestions</span>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {suggestions.map((suggestion, index) => (
          <button
            key={index}
            onClick={() => onSuggestionClick(suggestion)}
            className="text-left p-3 text-sm bg-white border border-gray-200 rounded-lg hover:border-blue-300 hover:bg-blue-50 transition-all duration-200 group"
          >
            <span className="text-gray-700 group-hover:text-blue-700">
              {suggestion}
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}