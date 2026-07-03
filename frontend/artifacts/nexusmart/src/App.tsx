import React, { useState } from "react";
import { Sidebar } from "./components/layout/Sidebar";
import { OverviewView } from "./components/views/OverviewView";
import { CatalogView } from "./components/views/CatalogView";
import { LogisticsView } from "./components/views/LogisticsView";
import { ChurnSimulatorView } from "./components/views/ChurnSimulatorView";
import { DatasetExplorerView } from "./components/views/DatasetExplorerView";
import { ModelMonitoringView } from "./components/views/ModelMonitoringView";
import { DataSourcesView } from "./components/views/DataSourcesView";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";

const queryClient = new QueryClient();

function MainApp() {
  const [currentView, setCurrentView] = useState("overview");

  return (
    <div className="flex h-screen w-full overflow-hidden bg-background text-foreground">
      <Sidebar currentView={currentView} setCurrentView={setCurrentView} />
      <main className="flex-1 overflow-auto relative z-0 p-4 md:p-8 bg-[radial-gradient(ellipse_at_top_right,_var(--tw-gradient-stops))] from-primary/10 via-background to-background">
        {currentView === "overview" && <OverviewView />}
        {currentView === "catalog" && <CatalogView />}
        {currentView === "logistics" && <LogisticsView />}
        {currentView === "churn" && <ChurnSimulatorView />}
        {currentView === "explorer" && <DatasetExplorerView />}
        {currentView === "models" && <ModelMonitoringView />}
        {currentView === "sources" && <DataSourcesView />}
      </main>
    </div>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <MainApp />
        <Toaster />
      </TooltipProvider>
    </QueryClientProvider>
  );
}

export default App;