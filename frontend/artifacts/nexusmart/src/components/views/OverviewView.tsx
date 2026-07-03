import React, { useState, useEffect } from "react";
import { useGetMetrics, useGetMonthlyTrends, useGetRevenueByGroup, customFetch } from "@workspace/api-client-react";
import { motion, AnimatePresence } from "framer-motion";
import { 
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, 
  BarChart, Bar, CartesianGrid, PieChart, Pie, Cell, Legend,
  LineChart, Line
} from "recharts";
import { 
  TrendingUp, ShoppingCart, DollarSign, Clock, LayoutGrid, 
  Trash2, RefreshCw, Layers, Database
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { useToast } from "@/hooks/use-toast";

interface Widget {
  id: string;
  title: string;
  query: string;
  chart_type: string;
  x_axis: string;
  y_axis: string;
}

const COLORS = ["#06B6D4", "#3B82F6", "#8B5CF6", "#EC4899", "#10B981", "#F59E0B"];

export function OverviewView() {
  const { toast } = useToast();
  const { data: metrics, isLoading: loadingMetrics, refetch: refetchMetrics } = useGetMetrics();
  const { data: trends, isLoading: loadingTrends, refetch: refetchTrends } = useGetMonthlyTrends();
  const { data: groups, isLoading: loadingGroups, refetch: refetchGroups } = useGetRevenueByGroup();

  // Custom widgets state
  const [widgets, setWidgets] = useState<Widget[]>([]);
  const [widgetData, setWidgetData] = useState<Record<string, any[]>>({});
  const [loadingWidgets, setLoadingWidgets] = useState(false);

  useEffect(() => {
    fetchWidgets();
  }, []);

  const fetchWidgets = async () => {
    setLoadingWidgets(true);
    try {
      const savedWidgets = await customFetch<Widget[]>("/api/db/widgets");
      setWidgets(savedWidgets);
      
      // Load data for each widget
      const dataMap: Record<string, any[]> = {};
      for (const w of savedWidgets) {
        try {
          const res = await customFetch<any[]>("/api/db/query", {
            method: "POST",
            body: JSON.stringify({ sql: w.query })
          });
          dataMap[w.id] = res;
        } catch (err) {
          dataMap[w.id] = [];
        }
      }
      setWidgetData(dataMap);
    } catch (e) {
      // Ignore widget load errors on first start
    } finally {
      setLoadingWidgets(false);
    }
  };

  const handleDeleteWidget = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await customFetch(`/api/db/widgets/${id}`, { method: "DELETE" });
      setWidgets(prev => prev.filter(w => w.id !== id));
      toast({
        title: "Chart removed",
        description: "Widget has been deleted from your Dashboard."
      });
    } catch (err: any) {
      toast({
        title: "Delete failed",
        description: err.message,
        variant: "destructive"
      });
    }
  };

  const handleRefreshAll = () => {
    refetchMetrics();
    refetchTrends();
    refetchGroups();
    fetchWidgets();
    toast({
      title: "Sync complete",
      description: "Successfully re-fetched all metrics."
    });
  };

  const formatSEK = (val?: number) => 
    val ? new Intl.NumberFormat('sv-SE', { style: 'currency', currency: 'SEK', maximumFractionDigits: 0 }).format(val) : "---";

  const containerVariants = {
    hidden: { opacity: 0 },
    show: { opacity: 1, transition: { staggerChildren: 0.1 } }
  };

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-12 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <header className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-extrabold text-white tracking-tight bg-clip-text bg-gradient-to-r from-white via-slate-200 to-slate-400">
            Analytics Lakehouse Dashboard
          </h2>
          <p className="text-sm text-slate-400 mt-1">
            Real-time lakehouse aggregation across Bronze, Silver and Gold layers.
          </p>
        </div>
        <Button 
          variant="outline" 
          size="sm" 
          onClick={handleRefreshAll}
          className="border-white/10 text-slate-300 hover:text-white hover:bg-white/5"
        >
          <RefreshCw className="w-4 h-4 mr-2" />
          Sync All
        </Button>
      </header>

      {/* KPI metrics row */}
      <motion.div 
        variants={containerVariants}
        initial="hidden"
        animate="show"
        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4"
      >
        <MetricCard 
          title="Total Revenue" 
          value={formatSEK(metrics?.hm_total_revenue_sek)} 
          subtext="Processed H&M sales"
          loading={loadingMetrics} 
          icon={DollarSign}
          color="text-emerald-400"
          glow="group-hover:shadow-[0_0_20px_rgba(16,185,129,0.15)]"
        />
        <MetricCard 
          title="Total Transactions" 
          value={metrics?.hm_total_transactions?.toLocaleString()} 
          subtext="Lakehouse record count"
          loading={loadingMetrics} 
          icon={ShoppingCart}
          color="text-cyan-400"
          glow="group-hover:shadow-[0_0_20px_rgba(6,182,212,0.15)]"
        />
        <MetricCard 
          title="Average Order Value" 
          value={`${metrics?.hm_avg_price_sek?.toFixed(2) || "---"} SEK`} 
          subtext="Per product transaction"
          loading={loadingMetrics} 
          icon={TrendingUp}
          color="text-violet-400"
          glow="group-hover:shadow-[0_0_20px_rgba(139,92,246,0.15)]"
        />
        <MetricCard 
          title="Logistics Lead Time" 
          value={`${metrics?.olist_avg_delivery_days?.toFixed(1) || "---"} Days`} 
          subtext="Average Brazilian transit"
          loading={loadingMetrics} 
          icon={Clock}
          color="text-pink-400"
          glow="group-hover:shadow-[0_0_20px_rgba(236,72,153,0.15)]"
        />
      </motion.div>

      {/* Main core charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-panel p-6 h-[400px] flex flex-col border border-white/10 shadow-2xl relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent pointer-events-none" />
          <h3 className="text-xs font-semibold text-muted-foreground mb-6 uppercase tracking-wider flex items-center gap-2">
            <Layers className="w-4 h-4 text-primary" /> Monthly Revenue Trend
          </h3>
          {loadingTrends ? <SkeletonChart /> : (
            <div className="flex-1 min-h-0">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trends}>
                  <defs>
                    <linearGradient id="colorRev" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.35}/>
                      <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                  <XAxis dataKey="month" stroke="rgba(255,255,255,0.4)" fontSize={11} tickLine={false} axisLine={false} />
                  <YAxis 
                    stroke="rgba(255,255,255,0.4)" 
                    fontSize={11} 
                    tickFormatter={(val) => `${(val / 1000).toFixed(0)}k`}
                    tickLine={false} 
                    axisLine={false}
                  />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#0f172a', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '8px' }}
                    itemStyle={{ color: 'hsl(var(--primary))' }}
                  />
                  <Area type="monotone" dataKey="revenue" stroke="hsl(var(--primary))" strokeWidth={2.5} fillOpacity={1} fill="url(#colorRev)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="glass-panel p-6 h-[400px] flex flex-col border border-white/10 shadow-2xl relative overflow-hidden">
          <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent pointer-events-none" />
          <h3 className="text-xs font-semibold text-muted-foreground mb-6 uppercase tracking-wider flex items-center gap-2">
            <Layers className="w-4 h-4 text-primary" /> Revenue by Product Group
          </h3>
          {loadingGroups ? <SkeletonChart /> : (
            <div className="flex-1 min-h-0">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={groups} margin={{ bottom: 35 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                  <XAxis 
                    dataKey="group_name" 
                    stroke="rgba(255,255,255,0.4)" 
                    fontSize={9} 
                    angle={-45} 
                    textAnchor="end"
                    interval={0}
                    tickLine={false} 
                    axisLine={false}
                  />
                  <YAxis 
                    stroke="rgba(255,255,255,0.4)" 
                    fontSize={11} 
                    tickFormatter={(val) => `${(val / 1000).toFixed(0)}k`}
                    tickLine={false} 
                    axisLine={false}
                  />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#0f172a', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '8px' }}
                    cursor={{ fill: 'rgba(255,255,255,0.03)' }}
                  />
                  <Bar dataKey="revenue" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Dynamic Pinned Custom Charts section */}
      <div className="space-y-4">
        <h3 className="text-sm font-semibold text-white uppercase tracking-wider flex items-center gap-2">
          <LayoutGrid className="w-4 h-4 text-primary" /> Pinned Lakehouse Insights
        </h3>
        
        {widgets.length === 0 ? (
          <div className="text-center py-16 text-muted-foreground border-2 border-dashed border-white/5 rounded-2xl bg-black/10">
            No pinned custom charts. Open the <b>Lakehouse Workspace</b> to write custom SQL queries and pin charts here.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {widgets.map((w) => {
              const data = widgetData[w.id] || [];
              return (
                <div key={w.id} className="glass-panel p-6 h-[380px] flex flex-col border border-white/10 shadow-2xl relative overflow-hidden group">
                  <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent pointer-events-none" />
                  <div className="flex justify-between items-center mb-6">
                    <h4 className="text-sm font-bold text-white tracking-wide">{w.title}</h4>
                    <Button 
                      variant="ghost" 
                      size="sm" 
                      onClick={(e) => handleDeleteWidget(w.id, e)}
                      className="text-slate-400 hover:text-red-400 hover:bg-white/5 h-8 w-8 p-0 rounded-lg"
                    >
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>

                  <div className="flex-1 min-h-0">
                    {data.length === 0 ? (
                      <div className="flex items-center justify-center h-full text-xs text-muted-foreground animate-pulse">
                        Loading widget data...
                      </div>
                    ) : (
                      <ResponsiveContainer width="100%" height="100%">
                        {w.chart_type === "bar" ? (
                          <BarChart data={data}>
                            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                            <XAxis dataKey={w.x_axis} stroke="rgba(255,255,255,0.4)" fontSize={10} tickLine={false} />
                            <YAxis stroke="rgba(255,255,255,0.4)" fontSize={10} tickLine={false} />
                            <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: "8px" }} />
                            <Bar dataKey={w.y_axis} fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
                          </BarChart>
                        ) : w.chart_type === "line" ? (
                          <LineChart data={data}>
                            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                            <XAxis dataKey={w.x_axis} stroke="rgba(255,255,255,0.4)" fontSize={10} tickLine={false} />
                            <YAxis stroke="rgba(255,255,255,0.4)" fontSize={10} tickLine={false} />
                            <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: "8px" }} />
                            <Line type="monotone" dataKey={w.y_axis} stroke="hsl(var(--primary))" strokeWidth={2.5} dot={{ r: 3 }} />
                          </LineChart>
                        ) : w.chart_type === "area" ? (
                          <AreaChart data={data}>
                            <defs>
                              <linearGradient id={`areaGlow-${w.id}`} x1="0" y1="0" x2="0" y2="1">
                                <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.35}/>
                                <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
                              </linearGradient>
                            </defs>
                            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                            <XAxis dataKey={w.x_axis} stroke="rgba(255,255,255,0.4)" fontSize={10} tickLine={false} />
                            <YAxis stroke="rgba(255,255,255,0.4)" fontSize={10} tickLine={false} />
                            <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: "8px" }} />
                            <Area type="monotone" dataKey={w.y_axis} stroke="hsl(var(--primary))" strokeWidth={2} fill={`url(#areaGlow-${w.id})`} />
                          </AreaChart>
                        ) : (
                          <PieChart>
                            <Pie
                              data={data}
                              dataKey={w.y_axis}
                              nameKey={w.x_axis}
                              cx="50%"
                              cy="50%"
                              outerRadius={80}
                              innerRadius={45}
                              paddingAngle={3}
                            >
                              {data.map((_, index) => (
                                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                              ))}
                            </Pie>
                            <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "rgba(255,255,255,0.1)", borderRadius: "8px" }} />
                          </PieChart>
                        )}
                      </ResponsiveContainer>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

function MetricCard({ title, value, subtext, loading, icon: Icon, color, glow }: any) {
  return (
    <div className={`glass-panel p-6 border-t-2 border-t-primary/50 relative overflow-hidden group transition-all duration-300 ${glow}`}>
      <div className="absolute inset-0 bg-primary/5 opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none" />
      <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">{title}</h3>
      {loading ? (
        <div className="h-8 w-24 bg-white/10 animate-pulse rounded mt-1" />
      ) : (
        <div className="flex justify-between items-end">
          <div>
            <div className="text-3xl font-extrabold text-white tracking-tight">{value}</div>
            <p className="text-[10px] text-slate-400 mt-1">{subtext}</p>
          </div>
          <Icon className={`w-8 h-8 opacity-25 group-hover:opacity-85 transition-all duration-300 ${color}`} />
        </div>
      )}
    </div>
  );
}

function SkeletonChart() {
  return (
    <div className="w-full h-full flex items-end gap-2 pb-8 animate-pulse">
      {[40, 70, 45, 90, 60, 30, 80, 50, 65, 85].map((h, i) => (
        <div key={i} className="flex-1 bg-white/5 rounded-t-sm" style={{ height: `${h}%` }} />
      ))}
    </div>
  );
}