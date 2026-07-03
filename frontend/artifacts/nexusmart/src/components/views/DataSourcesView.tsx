import React, { useState, useEffect } from "react";
import { customFetch } from "@workspace/api-client-react";
import { 
  FileSpreadsheet, Play, CheckCircle, XCircle, AlertCircle,
  Database, RefreshCw, UploadCloud, Info
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { useToast } from "@/hooks/use-toast";

interface DataSource {
  name: string;
  type: string;
  path: string;
  description: string;
  exists: boolean;
  schema: Record<string, string>;
  partition_by: string[];
  compression: string;
  bronze_path: string;
}

interface PipelineStatus {
  status: string;
  message: string;
  elapsed_seconds?: number | null;
  error?: string | null;
  current_stage?: string | null;
  stages?: any[] | null;
}

export function DataSourcesView() {
  const { toast } = useToast();
  const [sources, setSources] = useState<DataSource[]>([]);
  const [loadingSources, setLoadingSources] = useState(false);
  const [ingestingSource, setIngestingSource] = useState<string | null>(null);

  // Pipeline execution tracking
  const [pipelineStatus, setPipelineStatus] = useState<PipelineStatus | null>(null);
  const [runningPipeline, setRunningPipeline] = useState(false);

  useEffect(() => {
    fetchSources();
    fetchPipelineStatus();
    
    // Poll pipeline status if running
    const interval = setInterval(() => {
      fetchPipelineStatus();
    }, 3000);
    
    return () => clearInterval(interval);
  }, []);

  const fetchSources = async () => {
    setLoadingSources(true);
    try {
      const data = await customFetch<DataSource[]>("/api/sources");
      setSources(data);
    } catch (e: any) {
      toast({
        title: "Error listing sources",
        description: e.message,
        variant: "destructive"
      });
    } finally {
      setLoadingSources(false);
    }
  };

  const fetchPipelineStatus = async () => {
    try {
      const data = await customFetch<PipelineStatus>("/api/pipeline-status");
      setPipelineStatus(data);
      setRunningPipeline(data.status === "running");
    } catch (e) {
      // Ignore poll errors
    }
  };

  const handleIngest = async (name: string) => {
    setIngestingSource(name);
    try {
      const res = await customFetch<any>(`/api/ingest/${name}`, {
        method: "POST"
      });
      toast({
        title: "Ingestion complete!",
        description: `Successfully loaded ${res.rows.toLocaleString()} rows into Bronze.`
      });
      fetchSources();
    } catch (e: any) {
      toast({
        title: "Ingestion failed",
        description: e.message,
        variant: "destructive"
      });
    } finally {
      setIngestingSource(null);
    }
  };

  const handleRunPipeline = async () => {
    setRunningPipeline(true);
    try {
      await customFetch("/api/run-pipeline", {
        method: "POST"
      });
      toast({
        title: "Pipeline triggered",
        description: "Medallion ETL execution started in background."
      });
      fetchPipelineStatus();
    } catch (e: any) {
      toast({
        title: "Execution failed",
        description: e.message,
        variant: "destructive"
      });
      setRunningPipeline(false);
    }
  };

  const [dirPath, setDirPath] = useState("");
  const [scanning, setScanning] = useState(false);

  const handleIngestDirectory = async () => {
    if (!dirPath) {
      toast({
        title: "Directory path required",
        description: "Please enter a valid local directory path.",
        variant: "destructive"
      });
      return;
    }
    setScanning(true);
    try {
      const res = await customFetch<any>("/api/ingest/directory", {
        method: "POST",
        body: JSON.stringify({ directory_path: dirPath })
      });
      const succeeded = res.ingested.filter((i: any) => i.success);
      toast({
        title: "Scan & Ingestion Complete",
        description: `Discovered and ingested ${succeeded.length} files successfully.`
      });
      fetchSources();
      setDirPath("");
    } catch (e: any) {
      toast({
        title: "Scan failed",
        description: e.message,
        variant: "destructive"
      });
    } finally {
      setScanning(false);
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <header className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-extrabold text-white tracking-tight bg-clip-text bg-gradient-to-r from-white via-slate-200 to-slate-400">
            Lakehouse Ingestion & ETL
          </h2>
          <p className="text-sm text-muted-foreground mt-1">
            Manage data source catalog and trigger stages of the medallion architecture.
          </p>
        </div>
        <div className="flex gap-3">
          <Button
            variant="outline"
            size="sm"
            onClick={fetchSources}
            disabled={loadingSources}
            className="border-white/10 text-slate-300 hover:text-white"
          >
            <RefreshCw className={`w-4 h-4 mr-2 ${loadingSources ? "animate-spin" : ""}`} />
            Sync Sources
          </Button>
          <Button
            onClick={handleRunPipeline}
            disabled={runningPipeline}
            className="bg-primary hover:bg-primary/80 text-white font-medium shadow-lg shadow-primary/20 transition-all duration-300"
          >
            <Play className="w-4 h-4 mr-2" />
            {runningPipeline ? "Pipeline Running..." : "Run Full ETL Pipeline"}
          </Button>
        </div>
      </header>

      {/* Directory Scan Input Card */}
      <div className="glass-panel p-5 border border-white/10 relative overflow-hidden flex flex-col md:flex-row gap-4 items-center justify-between shadow-2xl">
        <div className="space-y-1 w-full md:w-2/3">
          <h4 className="text-sm font-bold text-white flex items-center gap-2">
            <Database className="w-4 h-4 text-primary" />
            Bulk Import Local Folder
          </h4>
          <p className="text-xs text-muted-foreground">
            Enter a local directory path. The system will scan recursively for CSV, JSON, and Parquet files, register them, and load them to Bronze.
          </p>
        </div>
        <div className="flex gap-2 w-full md:w-1/3">
          <input
            type="text"
            placeholder="e.g. D:\my_datasets\"
            value={dirPath}
            onChange={(e) => setDirPath(e.target.value)}
            className="flex-1 bg-black/40 border border-white/10 rounded-lg px-3 py-1.5 text-xs text-white placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary"
          />
          <Button
            onClick={handleIngestDirectory}
            disabled={scanning}
            className="bg-primary hover:bg-primary/85 text-white text-xs h-9 px-4 font-semibold shrink-0"
          >
            {scanning ? <RefreshCw className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : <UploadCloud className="w-3.5 h-3.5 mr-1.5" />}
            Scan & Import
          </Button>
        </div>
      </div>

      {/* Pipeline Status Banner */}
      {pipelineStatus && pipelineStatus.status !== "idle" && (
        <div className={`glass-panel p-5 border-l-4 relative overflow-hidden flex flex-col md:flex-row md:items-center justify-between gap-4 ${
          pipelineStatus.status === "running" ? "border-l-cyan-400" :
          pipelineStatus.status === "success" ? "border-l-emerald-500" : "border-l-red-500"
        }`}>
          <div className="space-y-1">
            <h4 className="text-sm font-bold text-white flex items-center gap-2">
              <Database className="w-4 h-4 text-primary" />
              Lakehouse ETL: {pipelineStatus.status.toUpperCase()}
            </h4>
            <p className="text-xs text-slate-300 font-medium">
              {pipelineStatus.message} {pipelineStatus.elapsed_seconds ? `(${pipelineStatus.elapsed_seconds}s)` : ""}
            </p>
            {pipelineStatus.status === "running" && pipelineStatus.current_stage && (
              <p className="text-[10px] text-primary">Current Stage: {pipelineStatus.current_stage}</p>
            )}
            {pipelineStatus.error && (
              <p className="text-xs text-red-400 bg-red-950/20 p-2 rounded border border-red-500/10 mt-2 font-mono">
                Error: {pipelineStatus.error}
              </p>
            )}
          </div>
          {pipelineStatus.status === "running" && (
            <div className="flex items-center gap-3">
              <RefreshCw className="w-5 h-5 text-primary animate-spin" />
              <div className="w-32 h-1.5 bg-white/10 rounded-full overflow-hidden">
                <div className="h-full bg-primary animate-pulse w-2/3 rounded-full" />
              </div>
            </div>
          )}
        </div>
      )}

      {/* Sources Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 space-y-4">
          <h3 className="text-sm font-semibold text-white uppercase tracking-wider">
            Registered Data Sources
          </h3>
          {loadingSources ? (
            <div className="space-y-3 animate-pulse">
              {[...Array(5)].map((_, i) => (
                <div key={i} className="h-20 bg-white/5 rounded-xl" />
              ))}
            </div>
          ) : (
            <div className="space-y-3">
              {sources.map((src) => (
                <div key={src.name} className="glass-panel p-5 border border-white/5 flex flex-col md:flex-row justify-between items-start md:items-center gap-4 hover:border-white/10 transition-all">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <FileSpreadsheet className="w-5 h-5 text-primary" />
                      <span className="font-bold text-white text-sm">{src.name}</span>
                      <span className="text-[10px] uppercase font-mono bg-white/5 px-2 py-0.5 rounded text-slate-400">
                        {src.type}
                      </span>
                      {src.exists ? (
                        <span className="flex items-center gap-1 text-[10px] text-emerald-400 font-medium">
                          <CheckCircle className="w-3 h-3" /> Raw Found
                        </span>
                      ) : (
                        <span className="flex items-center gap-1 text-[10px] text-amber-400 font-medium">
                          <AlertCircle className="w-3 h-3" /> Raw Missing
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-400">{src.description || "No description provided."}</p>
                    <p className="text-[10px] text-slate-500 font-mono truncate max-w-lg">
                      Source: {src.path}
                    </p>
                  </div>

                  <Button
                    size="sm"
                    onClick={() => handleIngest(src.name)}
                    disabled={!src.exists || ingestingSource === src.name}
                    className="w-full md:w-auto bg-white/5 border border-white/10 text-white hover:bg-primary hover:border-transparent transition-all"
                  >
                    {ingestingSource === src.name ? (
                      <RefreshCw className="w-3.5 h-3.5 mr-2 animate-spin" />
                    ) : (
                      <UploadCloud className="w-3.5 h-3.5 mr-2" />
                    )}
                    Ingest
                  </Button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Info Column */}
        <div className="glass-panel p-6 border border-white/10 shadow-2xl relative overflow-hidden flex flex-col justify-between h-[450px]">
          <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent pointer-events-none" />
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-white uppercase tracking-wider flex items-center gap-2">
              <Info className="w-4 h-4 text-primary" /> Medallion Architecture
            </h3>
            <div className="space-y-3.5 text-xs text-slate-300">
              <div className="border-l-2 border-amber-500/50 pl-3">
                <span className="font-semibold text-white">BRONZE (Raw ingestion)</span>
                <p className="text-[11px] text-slate-400 mt-0.5">Ingests raw CSV/Parquet source files, enforces datatypes, and saves to Bronze partitioned Parquet formats.</p>
              </div>
              <div className="border-l-2 border-slate-500/50 pl-3">
                <span className="font-semibold text-white">SILVER (Cleaned & Enriched)</span>
                <p className="text-[11px] text-slate-400 mt-0.5">Cleans, formats, handles missing values, and builds key joined tables partition-by year and month.</p>
              </div>
              <div className="border-l-2 border-cyan-400/50 pl-3">
                <span className="font-semibold text-white">GOLD (Analytics Aggregates)</span>
                <p className="text-[11px] text-slate-400 mt-0.5">Builds analytical aggregate tables (monthly trends, top items, regional logistics) ready for sub-second dashboards.</p>
              </div>
            </div>
          </div>
          <div className="p-3.5 rounded-lg bg-black/40 border border-white/5 text-[10px] text-muted-foreground font-mono leading-relaxed">
            Configure datasets by editing <span className="text-primary">sources.yaml</span> in the root workspace directory.
          </div>
        </div>
      </div>
    </div>
  );
}
