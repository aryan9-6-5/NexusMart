import React from "react";
import { useGetPipelineStatus, useRunPipeline } from "@workspace/api-client-react";
import { cn } from "@/lib/utils";
import { 
  Activity, Database, RefreshCw, BarChart2, Layers, Map, 
  Target, Cpu, UploadCloud
} from "lucide-react";
import { Button } from "@/components/ui/button";

interface SidebarProps {
  currentView: string;
  setCurrentView: (view: string) => void;
}

export function Sidebar({ currentView, setCurrentView }: SidebarProps) {
  const pipelineQuery = useGetPipelineStatus({
    query: {
      queryKey: ["/api/pipeline-status"],
      refetchInterval: 3000
    }
  });
  const runPipeline = useRunPipeline();

  const isRunning = pipelineQuery.data?.status === "running";
  
  const navItems = [
    { id: "overview", label: "Overview & Revenue", icon: BarChart2 },
    { id: "catalog", label: "Catalog & Channels", icon: Layers },
    { id: "logistics", label: "Logistics & Geography", icon: Map },
    { id: "churn", label: "ML Churn Simulator", icon: Target },
    { id: "explorer", label: "Lakehouse Explorer", icon: Database },
    { id: "models", label: "Model Monitor", icon: Cpu },
    { id: "sources", label: "Data Ingestion", icon: UploadCloud },
  ];

  return (
    <div className="w-64 h-full flex flex-col glass-panel border-r border-white/10 shrink-0 z-10 hidden md:flex">
      <div className="p-6 border-b border-white/5">
        <div className="flex items-center gap-2 text-primary">
          <Activity className="w-6 h-6 animate-pulse" />
          <h1 className="text-xl font-bold tracking-tight text-white">NexusMart</h1>
        </div>
        <p className="text-xs text-muted-foreground mt-1 tracking-wider uppercase">Lakehouse Template</p>
      </div>

      <div className="p-4 flex-1 overflow-auto pr-2 custom-scrollbar">
        <nav className="space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = currentView === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setCurrentView(item.id)}
                className={cn(
                  "w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200",
                  isActive 
                    ? "bg-primary/20 text-primary border border-primary/30 shadow-md shadow-primary/5" 
                    : "text-muted-foreground hover:bg-white/5 hover:text-white"
                )}
              >
                <Icon className="w-4 h-4" />
                {item.label}
              </button>
            )
          })}
        </nav>
      </div>

      <div className="p-4 mt-auto border-t border-white/5 space-y-4">
        <div className="p-3 rounded-lg bg-black/40 border border-white/5 flex items-center gap-3">
          <Database className="w-4 h-4 text-muted-foreground" />
          <div className="flex-1">
            <p className="text-xs font-medium text-white">DuckDB + Parquet</p>
            <p className="text-[10px] text-muted-foreground">Cluster: Active</p>
          </div>
          <div className="w-2 h-2 rounded-full bg-success animate-pulse" />
        </div>

        <div className="space-y-2">
          {isRunning ? (
            <div className="p-3 rounded-lg border border-primary/30 bg-primary/10">
              <div className="flex justify-between text-xs mb-2">
                <span className="text-primary font-medium">ETL Pipeline Executing...</span>
                <span className="text-primary font-mono">{pipelineQuery.data?.elapsed_seconds}s</span>
              </div>
              <p className="text-[10px] text-primary/70">{pipelineQuery.data?.message || "Bronze → Silver → Gold layers..."}</p>
              <div className="h-1 w-full bg-primary/20 rounded-full mt-2 overflow-hidden">
                <div className="h-full bg-primary animate-pulse w-full rounded-full" />
              </div>
            </div>
          ) : pipelineQuery.data?.status === "error" ? (
            <div className="p-3 rounded-lg border border-danger/30 bg-danger/10">
              <p className="text-xs text-danger font-medium">Pipeline Failed</p>
              <p className="text-[10px] text-danger/70 mt-1">{pipelineQuery.data?.error}</p>
            </div>
          ) : pipelineQuery.data?.status === "success" ? (
            <div className="p-3 rounded-lg border border-success/30 bg-success/10 mb-2">
              <p className="text-xs text-success font-medium">ETL Sync Complete</p>
            </div>
          ) : null}
          
          <Button 
            className="w-full bg-white/5 hover:bg-white/10 text-white border border-white/10"
            size="sm"
            onClick={() => runPipeline.mutate(undefined, {
              onSuccess: () => pipelineQuery.refetch()
            })}
            disabled={isRunning || runPipeline.isPending}
          >
            <RefreshCw className={cn("w-4 h-4 mr-2", isRunning && "animate-spin")} />
            {isRunning ? "Running..." : "Re-run ETL Pipeline"}
          </Button>
        </div>
      </div>
    </div>
  );
}