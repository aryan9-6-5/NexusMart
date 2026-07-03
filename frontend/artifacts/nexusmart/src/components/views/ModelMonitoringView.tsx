import React, { useState, useEffect } from "react";
import { customFetch } from "@workspace/api-client-react";
import { motion } from "framer-motion";
import { 
  Target, RefreshCw, AlertTriangle, CheckCircle2, TrendingUp,
  Cpu, History, BarChart3, Activity
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { useToast } from "@/hooks/use-toast";
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, 
  CartesianGrid, AreaChart, Area
} from "recharts";

interface ModelInfo {
  name: string;
  latest_version: number;
  latest_accuracy: number;
  trained_at: string;
  total_versions: number;
}

interface DriftReport {
  model_name: string;
  current_accuracy: number;
  baseline_accuracy: number;
  drift_detected: boolean;
  drift_magnitude: number;
  recommendation: string;
  history_length: number;
}

interface HistoryItem {
  version: number;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  trained_at: string;
  training_rows: number;
}

interface ModelHistory {
  model_name: string;
  total_versions: number;
  current_accuracy: number;
  best_accuracy: number;
  worst_accuracy: number;
  average_accuracy: number;
  drift_detected: boolean;
  recommendation: string;
  history: HistoryItem[];
}

export function ModelMonitoringView() {
  const { toast } = useToast();
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [selectedModel, setSelectedModel] = useState<string>("churn");
  const [historyData, setHistoryData] = useState<ModelHistory | null>(null);
  const [driftReport, setDriftReport] = useState<DriftReport | null>(null);
  
  const [loadingModels, setLoadingModels] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [retraining, setRetraining] = useState(false);

  useEffect(() => {
    fetchModels();
  }, []);

  useEffect(() => {
    if (selectedModel) {
      fetchModelDetails(selectedModel);
    }
  }, [selectedModel]);

  const fetchModels = async () => {
    setLoadingModels(true);
    try {
      const data = await customFetch<ModelInfo[]>("/api/models");
      setModels(data);
      if (data.length > 0 && !selectedModel) {
        setSelectedModel(data[0].name);
      }
    } catch (e: any) {
      toast({
        title: "Error listing models",
        description: e.message,
        variant: "destructive"
      });
    } finally {
      setLoadingModels(false);
    }
  };

  const fetchModelDetails = async (name: string) => {
    setLoadingHistory(true);
    try {
      const history = await customFetch<ModelHistory>(`/api/models/${name}/history`);
      setHistoryData(history);
      
      const drift = await customFetch<DriftReport>(`/api/models/${name}/drift`);
      setDriftReport(drift);
    } catch (e: any) {
      toast({
        title: "Error loading details",
        description: e.message,
        variant: "destructive"
      });
    } finally {
      setLoadingHistory(false);
    }
  };

  const handleRetrain = async () => {
    setRetraining(true);
    try {
      await customFetch(`/api/models/${selectedModel}/retrain`, {
        method: "POST"
      });
      toast({
        title: "Retraining complete",
        description: "Model registry successfully updated to newest version."
      });
      fetchModelDetails(selectedModel);
      fetchModels();
    } catch (e: any) {
      toast({
        title: "Retraining failed",
        description: e.message,
        variant: "destructive"
      });
    } finally {
      setRetraining(false);
    }
  };

  const formattedDate = (dateStr?: string) => {
    if (!dateStr) return "---";
    return new Date(dateStr).toLocaleString("sv-SE", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit"
    });
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <header className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-extrabold text-white tracking-tight bg-clip-text bg-gradient-to-r from-white via-slate-200 to-slate-400">
            Model Registry & Monitor
          </h2>
          <p className="text-sm text-muted-foreground mt-1">
            Tracking machine learning version history, classification performance, and feature drift.
          </p>
        </div>
        <div className="flex gap-3">
          <select
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
            className="bg-slate-900 border border-white/10 rounded-lg py-1.5 px-3 text-sm text-white focus:outline-none focus:ring-2 focus:ring-primary"
          >
            {models.map((m) => (
              <option key={m.name} value={m.name}>
                {m.name} (v{m.latest_version})
              </option>
            ))}
          </select>
          <Button 
            onClick={handleRetrain} 
            disabled={retraining || loadingHistory}
            className="bg-primary hover:bg-primary/80 text-white font-medium shadow-lg shadow-primary/20 transition-all duration-300"
          >
            <RefreshCw className={`w-4 h-4 mr-2 ${retraining ? "animate-spin" : ""}`} />
            {retraining ? "Training..." : "Retrain Model"}
          </Button>
        </div>
      </header>

      {loadingHistory ? (
        <div className="flex flex-col items-center justify-center py-40 gap-3">
          <RefreshCw className="w-8 h-8 text-primary animate-spin" />
          <span className="text-sm text-slate-400">Loading model performance metrics...</span>
        </div>
      ) : historyData ? (
        <div className="space-y-6">
          {/* Top Row: Metrics Overview */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <MetricCard 
              title="Current Accuracy" 
              value={`${(historyData.current_accuracy * 100).toFixed(1)}%`}
              subtext={`Version ${historyData.total_versions}`}
              icon={Target}
              color="text-cyan-400"
            />
            <MetricCard 
              title="Best Accuracy" 
              value={`${(historyData.best_accuracy * 100).toFixed(1)}%`}
              subtext="Highest recorded"
              icon={TrendingUp}
              color="text-emerald-400"
            />
            <MetricCard 
              title="Total Runs" 
              value={historyData.total_versions.toString()}
              subtext="Model version count"
              icon={History}
              color="text-violet-400"
            />
            <div className={`glass-panel p-6 border-t-2 relative overflow-hidden group ${
              driftReport?.drift_detected ? "border-t-red-500" : "border-t-emerald-500"
            }`}>
              <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">Model Drift</h3>
              <div className="flex items-center justify-between">
                <div>
                  <div className={`text-2xl font-bold tracking-tight ${
                    driftReport?.drift_detected ? "text-red-400" : "text-emerald-400"
                  }`}>
                    {driftReport?.drift_detected ? "Drift Detected" : "Stable Health"}
                  </div>
                  <p className="text-[10px] text-muted-foreground mt-1">
                    {driftReport?.drift_magnitude ? `Diff: ${(driftReport.drift_magnitude * 100).toFixed(1)}%` : "No change"}
                  </p>
                </div>
                {driftReport?.drift_detected ? (
                  <AlertTriangle className="w-6 h-6 text-red-400 animate-pulse" />
                ) : (
                  <CheckCircle2 className="w-6 h-6 text-emerald-400" />
                )}
              </div>
            </div>
          </div>

          {/* Recommendation Banner */}
          {driftReport && (
            <div className={`p-4 rounded-xl border flex gap-3 items-center ${
              driftReport.drift_detected 
                ? "bg-red-950/20 border-red-500/20 text-red-300" 
                : "bg-emerald-950/20 border-emerald-500/20 text-emerald-300"
            }`}>
              {driftReport.drift_detected ? (
                <AlertTriangle className="w-5 h-5 shrink-0 text-red-400" />
              ) : (
                <CheckCircle2 className="w-5 h-5 shrink-0 text-emerald-400" />
              )}
              <span className="text-sm font-medium">{driftReport.recommendation}</span>
            </div>
          )}

          {/* Chart Section */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Accuracy Trend Chart */}
            <div className="glass-panel p-6 h-[400px] flex flex-col lg:col-span-2">
              <h3 className="text-sm font-medium text-muted-foreground mb-6 uppercase tracking-wider flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-primary" /> Training Performance History
              </h3>
              <div className="flex-1 min-h-0">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={historyData.history}>
                    <defs>
                      <linearGradient id="colorAcc" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                    <XAxis dataKey="version" stroke="rgba(255,255,255,0.4)" fontSize={11} tickFormatter={(val) => `v${val}`} tickLine={false} />
                    <YAxis domain={[0.6, 0.8]} stroke="rgba(255,255,255,0.4)" fontSize={11} tickFormatter={(val) => `${(val * 100).toFixed(0)}%`} tickLine={false} />
                    <Tooltip 
                      contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: "8px" }}
                      formatter={(val: number) => [`${(val * 100).toFixed(1)}%`, 'Accuracy']}
                    />
                    <Area type="monotone" dataKey="accuracy" stroke="hsl(var(--primary))" strokeWidth={2.5} fillOpacity={1} fill="url(#colorAcc)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Run History List */}
            <div className="glass-panel p-6 h-[400px] flex flex-col">
              <h3 className="text-sm font-medium text-muted-foreground mb-4 uppercase tracking-wider flex items-center gap-2">
                <Activity className="w-4 h-4 text-primary" /> Run Log
              </h3>
              <div className="flex-1 overflow-auto pr-2 custom-scrollbar space-y-3">
                {historyData.history.slice().reverse().map((run) => (
                  <div key={run.version} className="p-3 bg-black/40 rounded-lg border border-white/5 space-y-1.5 hover:border-white/10 transition-all">
                    <div className="flex justify-between items-center text-xs">
                      <span className="font-semibold text-white">Version {run.version}</span>
                      <span className="text-[10px] text-muted-foreground">{formattedDate(run.trained_at)}</span>
                    </div>
                    <div className="grid grid-cols-3 gap-2 text-center pt-1 border-t border-white/5">
                      <div>
                        <p className="text-[9px] text-slate-500 uppercase">Acc</p>
                        <p className="text-xs font-mono text-cyan-400 font-semibold">{(run.accuracy * 100).toFixed(1)}%</p>
                      </div>
                      <div>
                        <p className="text-[9px] text-slate-500 uppercase">F1</p>
                        <p className="text-xs font-mono text-violet-400 font-semibold">{(run.f1_score * 100).toFixed(1)}%</p>
                      </div>
                      <div>
                        <p className="text-[9px] text-slate-500 uppercase">Rows</p>
                        <p className="text-xs font-mono text-slate-300 font-semibold">{run.training_rows.toLocaleString()}</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      ) : (
        <div className="text-center py-20 text-muted-foreground border-2 border-dashed border-white/5 rounded-xl">
          No trained models found in registry. Build the pipeline to register the model.
        </div>
      )}
    </div>
  );
}

function MetricCard({ title, value, subtext, icon: Icon, color }: any) {
  return (
    <div className="glass-panel p-6 border-t-2 border-t-primary/50 relative overflow-hidden group">
      <div className="absolute inset-0 bg-primary/5 opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none" />
      <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">{title}</h3>
      <div className="flex justify-between items-end">
        <div>
          <div className="text-3xl font-extrabold text-white tracking-tight">{value}</div>
          <p className="text-[10px] text-slate-400 mt-1">{subtext}</p>
        </div>
        <Icon className={`w-8 h-8 opacity-25 group-hover:opacity-80 transition-all duration-300 ${color}`} />
      </div>
    </div>
  );
}
