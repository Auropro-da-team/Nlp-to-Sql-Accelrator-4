import React, { useState, useRef, useEffect } from "react";
import { Send, MessageCircle, Database, History } from "lucide-react";
import { ChatMessage } from "./components/ChatMessage";
import { TypingIndicator } from "./components/TypingIndicator";
import logo from "./1.jpeg";
import backgroundImage from "./background.jpg";

interface Message {
  id: string;
  type: "user" | "assistant";
  content: string;
  sql?: string;
  rows?: Array<Record<string, any>>;
  row_count?: number;
  summary?: string;
  error?: string;
  timestamp: Date;
  chart_json?: any;
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

function App() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "1",
      type: "assistant",
      content:
        "Hello! I'm your SQL assistant. I can help you convert natural language questions into SQL queries. What would you like to know about your data?",
      timestamp: new Date(),
    },
  ]);
  const [inputMessage, setInputMessage] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const [copiedId, setCopiedId] = useState<string>("");
  const [activeTile, setActiveTile] = useState<"chat" | "schema" | "history" | "table" | "chart">("chat");
  const [schema, setSchema] = useState<string>("");
  const [history, setHistory] = useState<any[]>([]);
  const [chartData, setChartData] = useState<any>(null);
  const [tableData, setTableData] = useState<any[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping]);

  const fetchSchema = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/schema`);
      const data = await response.json();
      setSchema(`${data.schema}\n\n(Tables count: ${data.tables_count})`);
    } catch (error) {
      console.error("Error fetching schema:", error);
      setSchema("Failed to load schema");
    }
  };

  const fetchHistory = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/history`);
      const data = await response.json();
      setHistory(data.history || []);
    } catch (error) {
      console.error("Error fetching history:", error);
      setHistory([]);
    }
  };

  const handleSendMessage = async () => {
    if (!inputMessage.trim()) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      type: "user",
      content: inputMessage,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputMessage("");
    setIsTyping(true);

    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: inputMessage }),
      });
      const data = await response.json();

      console.log("Backend response:", data);

      if (data.chart_json) {
        setChartData(data.chart_json);
        const ct = data.chart_json.chart_type?.toLowerCase() || "";

        if (ct === "table") {
          setTableData(data.rows || []);
          setActiveTile("table");
        } else if (
          [
            "bar chart",
            "pie chart",
            "line chart",
            "area chart",
            "scatter plot",
            "map",
            "metric card",
          ].includes(ct)
        ) {
          setActiveTile("chart");
        } else {
          setActiveTile("chat");
        }
      } else if (data.rows && data.rows.length > 0) {
        setTableData(data.rows);
        setActiveTile("table");
      } else {
        setActiveTile("chat");
      }

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: "assistant",
        content: data.message,
        sql: data.sql,
        rows: data.rows,
        row_count: data.row_count,
        summary: data.summary,
        error: data.error,
        timestamp: new Date(),
        chart_json: data.chart_json || undefined,
      };

      setIsTyping(false);
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      console.error("Error sending message:", error);
      setIsTyping(false);
      setMessages((prev) => [
        ...prev,
        {
          id: (Date.now() + 1).toString(),
          type: "assistant",
          content: "Error connecting to the server",
          error: "Failed to process query",
          timestamp: new Date(),
        },
      ]);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleCopySQL = async (sql: string, messageId: string) => {
    await navigator.clipboard.writeText(sql);
    setCopiedId(messageId);
    setTimeout(() => setCopiedId(""), 2000);
  };

  const handleTileClick = async (tile: "chat" | "schema" | "history" | "table" | "chart") => {
    setActiveTile(tile);
    if (tile === "schema") await fetchSchema();
    if (tile === "history") await fetchHistory();
  };

  const AssistantAvatar = () => (
    <div className="relative flex items-center justify-center">
      <div className="absolute w-12 h-12 rounded-full bg-blue-400/40 animate-ping"></div>
      <div className="w-10 h-10 rounded-full bg-gradient-to-r from-blue-500 to-cyan-500 flex items-center justify-center shadow-lg border border-white/40 backdrop-blur-sm relative z-10">
        <MessageCircle className="w-5 h-5 text-white" />
      </div>
    </div>
  );

  return (
    <div
      className="min-h-screen flex flex-col"
      style={{
        backgroundImage: `url(${backgroundImage})`,
        backgroundSize: "cover",
        backgroundPosition: "center",
      }}
    >
      <div className="w-full max-w-5xl mx-auto">
        <div className="bg-white/60 backdrop-blur-sm rounded-t-2xl p-2 flex justify-between items-center border-b border-white/20">
          <div className="flex gap-2">
            <button
              onClick={() => handleTileClick("chat")}
              className={`px-4 py-2 rounded-lg flex items-center gap-2 ${
                activeTile === "chat" ? "bg-blue-500 text-white" : "bg-white/80 text-gray-700"
              }`}
            >
              <MessageCircle className="w-5 h-5" />
              Chat
            </button>
            <button
              onClick={() => handleTileClick("schema")}
              className={`px-4 py-2 rounded-lg flex items-center gap-2 ${
                activeTile === "schema" ? "bg-blue-500 text-white" : "bg-white/80 text-gray-700"
              }`}
            >
              <Database className="w-5 h-5" />
              Schema
            </button>
            <button
              onClick={() => handleTileClick("history")}
              className={`px-4 py-2 rounded-lg flex items-center gap-2 ${
                activeTile === "history" ? "bg-blue-500 text-white" : "bg-white/80 text-gray-700"
              }`}
            >
              <History className="w-5 h-5" />
              History
            </button>
          </div>
          <img src={logo} alt="logo" className="h-20 w-25" />
        </div>

        <div className="w-full max-w-5xl mx-auto">
          {(activeTile === "chat" || activeTile === "table" || activeTile === "chart") && (
            <div
              className="bg-white/60 backdrop-blur-sm rounded-b-2xl shadow-xl border border-white/20 p-4"
              style={{ minHeight: "calc(75vh + 100px)" }} // Ensure space for input
            >
              <div
                className="space-y-4 overflow-y-auto scroll-smooth scrollbar scrollbar-thumb-rounded scrollbar-track-rounded scrollbar-w-2 scrollbar-thumb-gray-400 scrollbar-track-gray-100 "
                style={{ height: "70vh", maxHeight: "70vh" }} // Fixed height for chat messages
              >
                {messages.map((message) => (
                  <ChatMessage
                    key={message.id}
                    message={message}
                    onCopySQL={(sql) => handleCopySQL(sql, message.id)}
                    copiedId={copiedId}
                    assistantAvatar={<AssistantAvatar />}
                  />
                ))}
                {isTyping && <TypingIndicator assistantAvatar={<AssistantAvatar />} />}
                <div ref={messagesEndRef} />
              </div>
              <div className="mt-4">
                <div className="flex gap-2 items-center bg-transparent p-2 rounded-xl">
                  <div className="flex-1">
                    <textarea
                      ref={inputRef}
                      value={inputMessage}
                      onChange={(e) => setInputMessage(e.target.value)}
                      onKeyDown={handleKeyDown}
                      placeholder="Ask me anything!"
                      className="w-full p-3 border border-gray-300 rounded-xl focus:ring-2 focus:border-transparent resize-none text-gray-900 placeholder-gray-500 bg-white/90"
                      rows={1}
                      style={{ minHeight: "44px", maxHeight: "90px" }}
                    />
                  </div>
                  <button
                    onClick={handleSendMessage}
                    disabled={!inputMessage.trim() || isTyping}
                    className="bg-gradient-to-r from-blue-500 to-teal-500 hover:from-blue-600 hover:to-teal-600 disabled:from-gray-300 disabled:to-gray-300 text-white p-3 rounded-xl font-medium flex items-center justify-center transition-all duration-200 transform hover:scale-105 disabled:hover:scale-100 disabled:cursor-not-allowed"
                    style={{ height: "44px", width: "44px", padding: "8px" }}
                  >
                    <Send className="h-5 w-5" />
                  </button>
                </div>
              </div>
            </div>
          )}

          {activeTile === "schema" && (
            <div className="bg-white/60 backdrop-blur-sm rounded-b-2xl shadow-xl border border-white/20 p-4 flex-1 ">
              <pre className="bg-gray-100 p-4 rounded-lg text-sm text-gray-800">{schema}</pre>
            </div>
          )}

          {activeTile === "history" && (
            <div className="bg-white/60 backdrop-blur-sm rounded-b-2xl shadow-xl border border-white/20 p-4 flex-1 overflow-y-auto">
              {history.length > 0 ? (
                <ul className="space-y-2">
                  {history.map((item, index) => (
                    <li key={index} className="p-3 bg-white rounded-lg shadow-sm">
                      <p className="text-sm text-gray-800">{item.query}</p>
                      <p className="text-xs text-gray-500 mt-1">
                        {new Date(item.timestamp).toLocaleString()}
                      </p>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-gray-500">No conversation history available.</p>
              )}
            </div>
          )}
        </div>
      </div>

      <footer className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
        <div className="text-center text-gray-600"></div>
      </footer>
    </div>
  );
}

export default App;