import React, { useState, useEffect } from "react";
import { customFetch } from "@workspace/api-client-react";
import { motion, AnimatePresence } from "framer-motion";
import { 
  Database, Play, Save, Trash2, Columns, Table as TableIcon, 
  BarChart4, LineChart, AreaChart as AreaIcon, PieChart as PieIcon, 
  ChevronRight, RefreshCw, AlertCircle, CheckCircle, Search
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useToast } from "@/hooks/use-toast";
import {
  ResponsiveContainer, BarChart, Bar, LineChart as RechartsLineChart, Line,
  AreaChart as RechartsAreaChart, Area, PieChart as RechartsPieChart, Pie, Cell,
  XAxis, YAxis, Tooltip, Legend, CartesianGrid
} from "recharts";

interface TableInfo {
  table_name: string;
  layer: string;
  row_count: number;
}

interface ColumnInfo {
  column_name: string;
  column_type: string;
  null: string;
}

const COLORS = ["#06B6D4", "#3B82F6", "#8B5CF6", "#EC4899", "#10B981", "#F59E0B"];

export function DatasetExplorerView() {
  const { toast } = useToast();
  const [tables, setTables] = useState<TableInfo[]>([]);
  const [selectedTable, setSelectedTable] = useState<string>("");
  const [schema, setSchema] = useState<ColumnInfo[]>([]);
  const [loadingTables, setLoadingTables] = useState(false);
  const [loadingSchema, setLoadingSchema] = useState(false);
  
  // Query Workspace
  const [sql, setSql] = useState<string>("SELECT * FROM sales_fact LIMIT 10");
  const [queryResult, setQueryResult] = useState<any[]>([]);
  const [loadingQuery, setLoadingQuery] = useState(false);
  const [queryError, setQueryError] = useState<string | null>(null);
  
  // Chart Builder
  const [chartType, setChartType] = useState<string>("table");
  const [xAxis, setXAxis] = useState<string>("");
  const [yAxis, setYAxis] = useState<string>("");
  const [widgetTitle, setWidgetTitle] = useState<string>("");
  const [savingWidget, setSavingWidget] = useState(false);

  useEffect(() => {
    fetchTables();
  }, []);

  useEffect(() => {
    if (selectedTable) {
      fetchSchema(selectedTable);
      setSql(`SELECT * FROM ${selectedTable} LIMIT 10`);
    }
  }, [selectedTable]);

  const fetchTables = async () => {
    setLoadingTables(true);
    try {
      const data = await customFetch<TableInfo[]>("/api/db/tables");
      setTables(data);
      if (data.length > 0 && !selectedTable) {
        setSelectedTable(data[0].table_name);
      }
    } catch (e: any) {
      toast({
        title: "Error fetching tables",
        description: e.message,
        variant: "destructive"
      });
    } finally {
      setLoadingTables(false);
    }
  };

  const fetchSchema = async (tableName: string) => {
    setLoadingSchema(true);
    try {
      const data = await customFetch<ColumnInfo[]>(`/api/db/schema/${tableName}`);
      setSchema(data);
    } catch (e: any) {
      toast({
        title: "Error fetching schema",
        description: e.message,
        variant: "destructive"
      });
    } finally {
      setLoadingSchema(false);
    }
  };

  const handleRunQuery = async () => {
    setLoadingQuery(true);
    setQueryError(null);
    try {
      const data = await customFetch<any[]>("/api/db/query", {
        method: "POST",
        body: JSON.stringify({ sql })
      });
      setQueryResult(data);
      
      // Auto-populate chart axis helpers
      if (data.length > 0) {
        const keys = Object.keys(data[0]);
        setXAxis(keys[0] || "");
        setYAxis(keys[1] || "");
      }
      toast({
        title: "Query complete",
        description: `Returned ${data.length} rows.`
      });
    } catch (e: any) {
      setQueryResult([]);
      setQueryError(e.message || "Unknown error occurred.");
    } finally {
      setLoadingQuery(false);
    }
  };

  const handleSaveWidget = async () => {
    if (!widgetTitle) {
      toast({
        title: "Widget title required",
        description: "Please enter a title for your custom chart.",
        variant: "destructive"
      });
      return;
    }
    setSavingWidget(true);
    try {
      await customFetch("/api/db/widgets", {
        method: "POST",
        body: JSON.stringify({
          title: widgetTitle,
          query: sql,
          chart_type: chartType,
          x_axis: xAxis,
          y_axis: yAxis
        })
      });
      toast({
        title: "Chart saved!",
        description: `"${widgetTitle}" has been pinned to your Dashboard.`
      });
      setWidgetTitle("");
    } catch (e: any) {
      toast({
        title: "Failed to save chart",
        description: e.message,
        variant: "destructive"
      });
    } finally {
      setSavingWidget(false);
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <header className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-extrabold text-white tracking-tight bg-clip-text bg-gradient-to-r from-white via-slate-200 to-slate-400">
            Lakehouse Workspace
          </h2>
          <p className="text-sm text-muted-foreground mt-1">
            Dynamic schema browser, SQL query builder, and custom chart editor.
          </p>
        </div>
        <Button 
          variant="outline" 
          size="sm" 
          onClick={fetchTables} 
          disabled={loadingTables}
          className="border-white/10 text-slate-300 hover:text-white hover:bg-white/5"
        >
          <RefreshCw className={`w-4 h-4 mr-2 ${loadingTables ? "animate-spin" : ""}`} />
          Refresh Schema
        </Button>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Sidebar: Schema Browser */}
        <div className="glass-panel p-5 flex flex-col h-[700px] border border-white/10 shadow-2xl relative overflow-hidden group">
          <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent pointer-events-none" />
          <div className="flex items-center gap-2 mb-4 text-primary font-semibold tracking-wide uppercase text-xs">
            <Database className="w-4 h-4" />
            <span>Table Browser</span>
          </div>

          <select
            value={selectedTable}
            onChange={(e) => setSelectedTable(e.target.value)}
            className="w-full bg-slate-900/80 border border-white/10 rounded-lg py-2 px-3 text-sm text-white focus:outline-none focus:ring-2 focus:ring-primary mb-4"
          >
            {tables.map((t) => (
              <option key={t.table_name} value={t.table_name}>
                {t.table_name} ({t.layer})
              </option>
            ))}
          </select>

          <div className="flex-1 overflow-auto pr-2 custom-scrollbar">
            <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-widest mb-2 flex items-center gap-1">
              <Columns className="w-3 h-3" /> Schema Info
            </h4>
            {loadingSchema ? (
              <div className="space-y-2 animate-pulse mt-4">
                {[...Array(6)].map((_, i) => (
                  <div key={i} className="h-6 bg-white/5 rounded" />
                ))}
              </div>
            ) : (
              <div className="space-y-1.5">
                {schema.map((c) => (
                  <div key={c.column_name} className="flex justify-between items-center text-xs py-1.5 border-b border-white/5">
                    <span className="font-mono text-white/90">{c.column_name}</span>
                    <span className="text-primary/70 bg-primary/10 px-1.5 py-0.5 rounded font-mono text-[10px]">
                      {c.column_type}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Main Workspace */}
        <div className="lg:col-span-3 space-y-6">
          {/* SQL Editor */}
          <div className="glass-panel p-6 border border-white/10 shadow-2xl relative overflow-hidden">
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-sm font-semibold text-white uppercase tracking-wider flex items-center gap-2">
                <TableIcon className="w-4 h-4 text-primary" /> SQL Query Builder
              </h3>
              <div className="flex gap-2">
                <Button 
                  size="sm" 
                  onClick={handleRunQuery} 
                  disabled={loadingQuery}
                  className="bg-primary hover:bg-primary/80 text-white font-medium shadow-lg shadow-primary/20 transition-all duration-300"
                >
                  <Play className="w-4 h-4 mr-2" />
                  Run SQL
                </Button>
              </div>
            </div>

            <textarea
              value={sql}
              onChange={(e) => setSql(e.target.value)}
              placeholder="SELECT * FROM silver_hm_sales_fact LIMIT 10"
              className="w-full h-36 bg-black/60 border border-white/10 rounded-lg p-4 font-mono text-sm text-cyan-400 focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent custom-scrollbar shadow-inner"
            />
            <p className="text-[10px] text-muted-foreground mt-2">
              Note: Only SELECT queries are permitted for safety. Short table aliases are fully supported.
            </p>
          </div>

          {/* Results & Visualization */}
          <div className="glass-panel p-6 border border-white/10 shadow-2xl min-h-[400px] flex flex-col relative overflow-hidden">
            <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 mb-6 border-b border-white/5 pb-4">
              <div className="flex gap-2 bg-black/40 p-1 rounded-lg border border-white/5">
                {[
                  { id: "table", label: "Data Grid", icon: TableIcon },
                  { id: "bar", label: "Bar", icon: BarChart4 },
                  { id: "line", label: "Line", icon: LineChart },
                  { id: "area", label: "Area", icon: AreaIcon },
                  { id: "pie", label: "Pie", icon: PieIcon }
                ].map((t) => {
                  const Icon = t.icon;
                  return (
                    <button
                      key={t.id}
                      onClick={() => setChartType(t.id)}
                      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                        chartType === t.id 
                          ? "bg-primary text-white shadow-md shadow-primary/20" 
                          : "text-muted-foreground hover:text-white"
                      }`}
                    >
                      <Icon className="w-3.5 h-3.5" />
                      {t.label}
                    </button>
                  );
                })}
              </div>

              {chartType !== "table" && queryResult.length > 0 && (
                <div className="flex flex-wrap gap-3 items-center w-full md:w-auto">
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-muted-foreground">X-Axis:</span>
                    <select
                      value={xAxis}
                      onChange={(e) => setXAxis(e.target.value)}
                      className="bg-slate-900 border border-white/10 rounded py-1 px-2 text-xs text-white"
                    >
                      {Object.keys(queryResult[0]).map(k => (
                        <option key={k} value={k}>{k}</option>
                      ))}
                    </select>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-muted-foreground">Y-Axis:</span>
                    <select
                      value={yAxis}
                      onChange={(e) => setYAxis(e.target.value)}
                      className="bg-slate-900 border border-white/10 rounded py-1 px-2 text-xs text-white"
                    >
                      {Object.keys(queryResult[0]).map(k => (
                        <option key={k} value={k}>{k}</option>
                      ))}
                    </select>
                  </div>

                  <div className="flex gap-2 items-center flex-1 md:flex-initial min-w-[200px]">
                    <Input 
                      placeholder="Dashboard Title"
                      value={widgetTitle}
                      onChange={(e) => setWidgetTitle(e.target.value)}
                      className="h-8 text-xs bg-black/40 border-white/10 text-white placeholder:text-muted-foreground"
                    />
                    <Button 
                      size="sm" 
                      onClick={handleSaveWidget} 
                      disabled={savingWidget}
                      className="h-8 bg-emerald-500 hover:bg-emerald-600 text-white text-xs px-3"
                    >
                      <Save className="w-3 h-3 mr-1" />
                      Pin
                    </Button>
                  </div>
                </div>
              )}
            </div>

            <div className="flex-1 flex flex-col justify-center">
              {loadingQuery ? (
                <div className="flex flex-col items-center justify-center py-20 gap-3">
                  <RefreshCw className="w-8 h-8 text-primary animate-spin" />
                  <span className="text-sm text-slate-400">Fetching query execution...</span>
                </div>
              ) : queryError ? (
                <div className="flex items-center gap-3 p-4 rounded-lg bg-red-950/30 border border-red-500/20 text-red-400">
                  <AlertCircle className="w-5 h-5 shrink-0" />
                  <span className="text-sm">{queryError}</span>
                </div>
              ) : queryResult.length === 0 ? (
                <div className="text-center py-20 text-muted-foreground border-2 border-dashed border-white/5 rounded-xl">
                  Write and execute a SQL query above to see results.
                </div>
              ) : chartType === "table" ? (
                <div className="overflow-auto max-h-[400px] border border-white/5 rounded-lg custom-scrollbar">
                  <table className="w-full text-xs text-left">
                    <thead className="text-[10px] text-muted-foreground uppercase bg-black/50 sticky top-0 backdrop-blur-md z-10 border-b border-white/5">
                      <tr>
                        {Object.keys(queryResult[0]).map((key) => (
                          <th key={key} className="px-4 py-3 font-semibold">{key}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/5">
                      {queryResult.map((row, idx) => (
                        <tr key={idx} className="hover:bg-white/5 transition-colors">
                          {Object.values(row).map((val: any, colIdx) => (
                            <td key={colIdx} className="px-4 py-2.5 font-mono text-slate-300">
                              {val === null ? <span className="text-slate-600">null</span> : String(val)}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="h-[350px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    {chartType === "bar" ? (
                      <BarChart data={queryResult}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                        <XAxis dataKey={xAxis} stroke="rgba(255,255,255,0.4)" fontSize={11} tickLine={false} />
                        <YAxis stroke="rgba(255,255,255,0.4)" fontSize={11} tickLine={false} />
                        <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: "8px" }} />
                        <Legend />
                        <Bar dataKey={yAxis} fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    ) : chartType === "line" ? (
                      <RechartsLineChart data={queryResult}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                        <XAxis dataKey={xAxis} stroke="rgba(255,255,255,0.4)" fontSize={11} tickLine={false} />
                        <YAxis stroke="rgba(255,255,255,0.4)" fontSize={11} tickLine={false} />
                        <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: "8px" }} />
                        <Legend />
                        <Line type="monotone" dataKey={yAxis} stroke="hsl(var(--primary))" strokeWidth={2.5} activeDot={{ r: 6 }} />
                      </RechartsLineChart>
                    ) : chartType === "area" ? (
                      <RechartsAreaChart data={queryResult}>
                        <defs>
                          <linearGradient id="chartArea" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.4}/>
                            <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
                          </linearGradient>
                        </defs>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                        <XAxis dataKey={xAxis} stroke="rgba(255,255,255,0.4)" fontSize={11} tickLine={false} />
                        <YAxis stroke="rgba(255,255,255,0.4)" fontSize={11} tickLine={false} />
                        <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: "8px" }} />
                        <Legend />
                        <Area type="monotone" dataKey={yAxis} stroke="hsl(var(--primary))" strokeWidth={2} fillOpacity={1} fill="url(#chartArea)" />
                      </RechartsAreaChart>
                    ) : (
                      <RechartsPieChart>
                        <Pie
                          data={queryResult}
                          dataKey={yAxis}
                          nameKey={xAxis}
                          cx="50%"
                          cy="50%"
                          outerRadius={110}
                          innerRadius={60}
                          paddingAngle={3}
                          label
                        >
                          {queryResult.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: "8px" }} />
                        <Legend />
                      </RechartsPieChart>
                    )}
                  </ResponsiveContainer>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
