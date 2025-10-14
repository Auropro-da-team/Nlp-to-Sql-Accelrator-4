import React from "react";
import { Bot, User, Copy, Check } from "lucide-react";
import {
  Chart as ChartJS,
  BarElement,
  LineElement,
  PointElement,
  CategoryScale,
  LinearScale,
  Title,
  Tooltip,
  Legend,
  ScatterController,
  ArcElement,
  Filler,
  DoughnutController,
} from "chart.js";
import { Bar, Line, Pie, Scatter, Doughnut } from "react-chartjs-2";

ChartJS.register(
  BarElement,
  LineElement,
  PointElement,
  CategoryScale,
  LinearScale,
  Title,
  Tooltip,
  Legend,
  ScatterController,
  ArcElement,
  Filler,
  DoughnutController
);

interface ChatMessageProps {
  message: {
    id: string;
    type: "user" | "assistant";
    content: string;
    sql?: string;
    timestamp: Date | string;
    chart_json?: any;
    rows?: Array<Record<string, any>>;
    summary?: string;
    error?: string;
  };
  onCopySQL?: (sql: string, messageId: string) => void;
  copiedId?: string;
  assistantAvatar?: React.ReactNode;
}

export function ChatMessage({ message, onCopySQL, copiedId, assistantAvatar }: ChatMessageProps) {
  const isUser = message.type === "user";
  const isCopied = copiedId === message.id;

  // Parse chart_json from message.content if not provided separately
  let chartData = message.chart_json;
  let displayContent = message.content;
  let analysisText = "";
  let suggestionText = "";

  if (!chartData && typeof message.content === "string") {
    const chartMatch = message.content.match(/```json\s*({[\s\S]*?})\s*```/);
    if (chartMatch && chartMatch[1]) {
      try {
        // Clean the JSON string by removing comments and ensuring array closure
        let cleanJson = chartMatch[1].replace(/\/\/.*$/gm, "").trim();
        const lastBracket = cleanJson.lastIndexOf("}");
        if (lastBracket !== -1) {
          cleanJson = cleanJson.substring(0, lastBracket + 1);
        }
        chartData = JSON.parse(cleanJson);
        console.log("Parsed chartData:", chartData);

        // Split content into analysis and suggestions
        const contentWithoutJson = message.content.replace(/```json\s*({[\s\S]*?})\s*```/, "").trim();
        const vizIndex = contentWithoutJson.indexOf("**Data Visualization:**");
        const askIndex = contentWithoutJson.indexOf("**Suggested Follow-up Questions:**");

        if (vizIndex !== -1 && askIndex !== -1 && askIndex > vizIndex) {
          analysisText = contentWithoutJson.substring(0, vizIndex).trim();
          suggestionText = contentWithoutJson.substring(askIndex).trim();
        } else if (vizIndex !== -1) {
          analysisText = contentWithoutJson.substring(0, vizIndex).trim();
          suggestionText = contentWithoutJson.substring(vizIndex + "**Data Visualization:**".length).trim();
        } else {
          analysisText = contentWithoutJson;
        }
      } catch (e) {
        console.error("Failed to parse chart JSON:", e, "Content:", message.content);
      }
    } else {
      console.warn("No JSON block found in content:", message.content);
      analysisText = message.content;
    }
  }

  const renderChart = (chartData: any) => {
    if (!chartData || !chartData.data || chartData.data.length === 0) {
      console.error("Invalid chart data:", chartData);
      return null;
    }

    const chartType = chartData.chart_type?.toLowerCase() || "";
    const normalizeKey = (str: string) =>
      str.toLowerCase().replace(/[^a-z0-9]/g, '_').replace(/_+/g, '_').replace(/^_|_$/g, '');

    let xKeyActual = chartData.x_label;
    let yKeyActual = chartData.y_label;
    let labels: any[] = [];
    let values: any[] = [];

    try {
      const first = chartData.data[0];
      const keys = Object.keys(first);
      const xNorm = normalizeKey(chartData.x_label || '');
      const yNorm = normalizeKey(chartData.y_label || '');
      const foundX = keys.find(k => normalizeKey(k) === xNorm);
      const foundY = keys.find(k => normalizeKey(k) === yNorm);
      xKeyActual = foundX || keys[0] || chartData.x_label;
      yKeyActual = foundY || keys[1] || chartData.y_label;
      labels = chartData.data.map((d: any) => d[xKeyActual]);
      values = chartData.data.map((d: any) => Number(d[yKeyActual]));
    } catch (error) {
      console.error("Error processing chart data:", error, "ChartData:", chartData);
    }

    let data: any = {};
    let options: any = {
      responsive: true,
      plugins: {
        legend: { display: true },
        title: { display: true, text: chartData.title },
        tooltip: { enabled: true },
      },
      scales: {},
    };

    switch (chartType) {
      case "bar_chart":
      case "column_chart":
        data = {
          labels,
          datasets: [
            {
              label: chartData.y_label,
              data: values,
              backgroundColor: "#3b82f6",
            },
          ],
        };
        options.scales = {
          x: { title: { display: true, text: chartData.x_label } },
          y: { title: { display: true, text: chartData.y_label }, beginAtZero: true },
        };
        return (
          <div className="mt-4 p-2 bg-white rounded shadow-sm max-w-full overflow-x-auto">
            <Bar data={data} options={options} height={200} width={300} />
          </div>
        );

      case "horizontal_bar":
        data = {
          labels,
          datasets: [
            {
              label: chartData.y_label,
              data: values,
              backgroundColor: "#3b82f6",
            },
          ],
        };
        options.indexAxis = 'y';
        options.scales = {
          x: { title: { display: true, text: chartData.x_label }, beginAtZero: true },
          y: { title: { display: true, text: chartData.y_label } },
        };
        return (
          <div className="mt-4 p-2 bg-white rounded shadow-sm max-w-full overflow-x-auto">
            <Bar data={data} options={options} height={200} width={300} />
          </div>
        );

      case "ordered_bar":
        // Sort data by values in descending order
        const sortedData = [...chartData.data].sort((a, b) => Number(b[yKeyActual]) - Number(a[yKeyActual]));
        const sortedLabels = sortedData.map((d: any) => d[xKeyActual]);
        const sortedValues = sortedData.map((d: any) => Number(d[yKeyActual]));
        data = {
          labels: sortedLabels,
          datasets: [
            {
              label: chartData.y_label,
              data: sortedValues,
              backgroundColor: "#3b82f6",
            },
          ],
        };
        options.scales = {
          x: { title: { display: true, text: chartData.x_label } },
          y: { title: { display: true, text: chartData.y_label }, beginAtZero: true },
        };
        return (
          <div className="mt-4 p-2 bg-white rounded shadow-sm max-w-full overflow-x-auto">
            <Bar data={data} options={options} height={200} width={300} />
          </div>
        );

      case "line_chart":
        data = {
          labels,
          datasets: [
            {
              label: chartData.y_label,
              data: values,
              borderColor: "#3b82f6",
              backgroundColor: "#3b82f6",
              fill: false,
              tension: 0.3,
            },
          ],
        };
        options.scales = {
          x: { title: { display: true, text: chartData.x_label } },
          y: { title: { display: true, text: chartData.y_label }, beginAtZero: true },
        };
        return (
          <div className="mt-4 p-2 bg-white rounded shadow-sm max-w-full overflow-x-auto">
            <Line data={data} options={options} height={200} width={300} />
          </div>
        );

      case "pie_chart":
        data = {
          labels,
          datasets: [
            {
              label: chartData.y_label,
              data: values,
              backgroundColor: [
                "#3b82f6",
                "#10b981",
                "#f59e0b",
                "#ef4444",
                "#8b5cf6",
                "#ec4899",
              ],
            },
          ],
        };
        return (
          <div className="mt-4 p-2 bg-white rounded shadow-sm max-w-full overflow-x-auto">
            <Pie data={data} options={{ plugins: { legend: { position: "right" } } }} height={50} width={50} />
          </div>
        );

      case "donut_chart":
        data = {
          labels,
          datasets: [
            {
              label: chartData.y_label,
              data: values,
              backgroundColor: [
                "#3b82f6",
                "#10b981",
                "#f59e0b",
                "#ef4444",
                "#8b5cf6",
                "#ec4899",
              ],
            },
          ],
        };
        options.plugins.legend.position = 'right';
        options.cutout = '50%'; // Creates the donut hole
        return (
          <div className="mt-4 p-2 bg-white rounded shadow-sm max-w-full overflow-x-auto">
            <Doughnut data={data} options={options} height={50} width={50} />
          </div>
        );

      case "area_chart":
        data = {
          labels,
          datasets: [
            {
              label: chartData.y_label,
              data: values,
              borderColor: "#3b82f6",
              backgroundColor: "rgba(59, 130, 246, 0.3)",
              fill: true,
              tension: 0.3,
            },
          ],
        };
        options.scales = {
          x: { title: { display: true, text: chartData.x_label } },
          y: { title: { display: true, text: chartData.y_label }, beginAtZero: true },
        };
        return (
          <div className="mt-4 p-2 bg-white rounded shadow-sm max-w-full overflow-x-auto">
            <Line data={data} options={options} height={200} width={300} />
          </div>
        );

      case "scatter_plot":
        const scatterDataPoints = chartData.data?.map((d: any) => ({
          x: Number(d[xKeyActual]),
          y: Number(d[yKeyActual]),
        })) || [];
        data = {
          datasets: [
            {
              label: chartData.y_label,
              data: scatterDataPoints,
              backgroundColor: "#3b82f6",
            },
          ],
        };
        options.scales = {
          x: { title: { display: true, text: chartData.x_label }, type: "linear", position: "bottom" },
          y: { title: { display: true, text: chartData.y_label }, beginAtZero: true },
        };
        return (
          <div className="mt-4 p-2 bg-white rounded shadow-sm max-w-full overflow-x-auto">
            <Scatter data={data} options={options} height={200} width={300} />
          </div>
        );

      case "map":
        return (
          <div className="mt-4 p-6 bg-white rounded shadow-sm max-w-full text-center text-gray-700 border border-gray-300">
            <h4 className="font-semibold mb-2">{chartData.title || "Map Visualization"}</h4>
            <p>Map visualization is not yet implemented in this interface.</p>
          </div>
        );

      case "metric_card":
        // Determine the value to display: prioritize chartData.value, then first value in data[0]
        let displayValue = chartData.value;
        if (displayValue === undefined && chartData.data && chartData.data[0]) {
          const firstKey = Object.keys(chartData.data[0])[0];
          displayValue = firstKey ? chartData.data[0][firstKey] : "N/A";
        }
        if (displayValue !== undefined && displayValue !== null && (typeof displayValue === 'string' || typeof displayValue === 'number')) {
          displayValue = typeof displayValue === 'number'
            ? displayValue.toLocaleString("en-US")
            : displayValue;
        } else {
          displayValue = "N/A";
        }
        return (
          <div className="mt-4 bg-white rounded shadow p-6 max-w-xs text-center mx-auto">
            <h4 className="font-semibold mb-4 text-gray-700">{chartData.title || "Metric Card"}</h4>
            <div className="text-xl font-bold text-black-600">
              {displayValue}
            </div>
          </div>
        );

      case "gauge_chart":
        // Gauge chart uses a single value (first value in data)
        const gaugeValue = values.length > 0 ? values[0] : 0;
        const maxValue = chartData.max_value || 100; // Default max value is 100 if not specified
        data = {
          labels: [chartData.y_label],
          datasets: [
            {
              label: chartData.y_label,
              data: [gaugeValue, maxValue - gaugeValue], // Value and remaining portion
              backgroundColor: ["#3b82f6", "#e5e7eb"],
              circumference: 180,
              rotation: 270,
            },
          ],
        };
        options.plugins.legend.display = false;
        options.cutout = '70%';
        options.circumference = 180;
        options.rotation = 270;
        return (
          <div className="mt-4 p-2 bg-white rounded shadow-sm max-w-xs text-center mx-auto">
            <h4 className="font-semibold mb-4 text-gray-700">{chartData.title || "Gauge"}</h4>
            <Doughnut data={data} options={options} height={100} width={100} />
            <div className="text-lg font-bold text-gray-800 mt-2">{gaugeValue.toLocaleString()}</div>
          </div>
        );

      case "data_table":
        return renderTable(chartData.data);

      default:
        console.warn("Unsupported chart type:", chartType);
        return null;
    }
  };

  const renderTable = (data?: Array<Record<string, any>>) => {
    if (!data || data.length === 0) return null;
    return (
      <div className="mt-4 overflow-x-auto max-w-full bg-white rounded shadow-sm p-2">
        <table className="min-w-max w-full table-auto border-collapse border border-gray-300">
          <thead>
            <tr>
              {Object.keys(data[0]).map((key) => (
                <th
                  key={key}
                  className="border border-gray-300 px-4 py-2 bg-gray-100 text-left text-xs font-semibold text-gray-700"
                >
                  {key}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.map((row, idx) => (
              <tr key={idx} className={idx % 2 === 0 ? "bg-gray-50" : "bg-white"}>
                {Object.values(row).map((val, i) => (
                  <td key={i} className="border border-gray-300 px-4 py-2 text-xs text-gray-800">
                    {val?.toString() ?? "-"}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {data.length < 185 && (
          <p className="mt-2 text-xs text-gray-600">
            Note: Only a sample of {data.length} records is shown. The full dataset contains 185 records.
          </p>
        )}
      </div>
    );
  };

  return (
    <div className={`flex gap-4 ${isUser ? "flex-row-reverse" : "flex-row"} mb-6`}>
      <div
        className={`flex-shrink-0 w-10 h-10 flex items-center justify-center ${
          isUser
            ? "bg-gradient-to-br from-blue-400 to-indigo-600 text-white shadow-lg shadow-blue-400/40 border border-white/20"
            : "bg-gradient-to-br from-emerald-400 to-teal-600 text-white shadow-lg shadow-emerald-400/40 border border-white/20"
        } rounded-xl backdrop-blur-md duration-300`}
      >
        {isUser ? (
          <User className="w-5 h-5 drop-shadow-md" />
        ) : (
          assistantAvatar || <Bot className="w-5 h-5 drop-shadow-md" />
        )}
      </div>

      <div className={`flex-1 max-w-3xl ${isUser ? "text-right" : "text-left"}`}>
        <div
          className={`inline-block p-4 rounded-2xl ${
            isUser
              ? "bg-blue-500 text-white rounded-br-md"
              : "bg-white border border-gray-200 rounded-bl-md shadow-sm"
          }`}
        >
          {/* Analysis text */}
          {analysisText && (
            <p className={`text-sm leading-relaxed ${isUser ? "text-white" : "text-gray-800"} mb-4`}>
              {analysisText}
            </p>
          )}

          {/* Chart */}
          {!isUser && chartData && renderChart(chartData)}

          {/* Suggestions */}
          {suggestionText && (
            <div className="mt-4 p-2 rounded text-xs text-gray-800">
              {suggestionText.includes("**Suggested Follow-up Questions:**") && (
                <p className="font-bold mb-2">
                  {suggestionText
                    .split("\n")[0]
                    .replace(/\*\*Suggested Follow-up Questions:\*\*/, 'Suggested Follow-up Questions:') // Remove stars and make bold
                    .replace(/•/g, '') // Remove bullet point from title
                    .trim()}
                </p>
              )}
              <ul className="list-disc pl-5">
                {suggestionText
                  .split("\n")
                  .filter((item) => item.trim() && !item.includes("**Suggested Follow-up Questions:**"))
                  .map((item, index) => (
                    <li key={index} className="mt-1">
                      {item
                        .replace(/^\s*-\s*/, '') // Remove leading dash and spaces
                        .trim()}
                    </li>
                  ))}
              </ul>
            </div>
          )}

          {!isUser && message.error && (
            <div className="mt-2 p-2 bg-red-100 border border-red-300 rounded text-xs text-red-700">
              ⚠️ Error: {message.error}
            </div>
          )}

          {!isUser && message.summary && (
            <div className="mt-2 p-2 bg-blue-50 border border-blue-200 rounded text-xs text-gray-800">
              📝 Summary: {message.summary}
            </div>
          )}

          {!isUser && message.sql && (
            <div className="mt-4 bg-gray-900 rounded-lg overflow-hidden">
              <div className="flex items-center justify-between px-4 py-2 bg-gray-800 border-b border-gray-700">
                <span className="text-xs font-medium text-gray-300">Generated SQL</span>
                <button
                  onClick={() => onCopySQL?.(message.sql!, message.id)}
                  className="flex items-center gap-1 px-2 py-1 text-xs text-gray-300 hover:text-white hover:bg-gray-700 rounded transition-colors"
                >
                  {isCopied ? (
                    <>
                      <Check className="w-3 h-3" />
                      <span>Copied!</span>
                    </>
                  ) : (
                    <>
                      <Copy className="w-3 h-3" />
                      <span>Copy</span>
                    </>
                  )}
                </button>
              </div>
              <pre className="p-4 text-sm text-gray-100 overflow-x-auto">
                <code>{message.sql}</code>
              </pre>
            </div>
          )}
        </div>
        <div className={`mt-1 text-xs text-gray-500 ${isUser ? "text-right" : "text-left"}`}>
          {new Date(message.timestamp).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </div>
      </div>
    </div>
  );
}