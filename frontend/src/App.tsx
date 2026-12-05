import InfrastructureManager from "./pages/InfrastructureManager";
import PipelineManager from "./pages/PipelineManager";
import { useEffect, useState } from "react";
import {
  LayoutDashboard,
  GitBranch,
  Cloud,
  Container,
  Settings,
  Activity,
  History,
  Bell,
  Search,
  CheckCircle2,
  Clock3,
  XCircle,
  Menu,
} from "lucide-react";

import {
  getDashboardStats,
  type DashboardStats,
} from "./services/api";

import HistoryPage from "./pages/History";
import "./App.css";

const navigation = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Pipeline Manager", icon: GitBranch },
  { name: "Infrastructure", icon: Cloud },
  { name: "Kubernetes", icon: Container },
  { name: "Automation", icon: Settings },
  { name: "Monitoring", icon: Activity },
  { name: "Execution History", icon: History },
];

function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadDashboard() {
      try {
        const data = await getDashboardStats();
        setStats(data);
        setError("");
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Backend connection failed"
        );
      }
    }

    void loadDashboard();

    const interval = window.setInterval(() => {
      void loadDashboard();
    }, 3000);

    return () => window.clearInterval(interval);
  }, []);

  const cards = [
    {
      title: "Total Executions",
      value: stats?.total_executions ?? "--",
      icon: Activity,
      className: "blue",
    },
    {
      title: "Successful Jobs",
      value: stats?.successful_jobs ?? "--",
      icon: CheckCircle2,
      className: "green",
    },
    {
      title: "Running Jobs",
      value: stats?.running_jobs ?? "--",
      icon: Clock3,
      className: "orange",
    },
    {
      title: "Failed Jobs",
      value: stats?.failed_jobs ?? "--",
      icon: XCircle,
      className: "red",
    },
  ];

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-logo">D</div>

          <div>
            <h2>DevSphere</h2>
            <span>Platform Engineering</span>
          </div>
        </div>

        <p className="nav-heading">WORKSPACE</p>

        <nav>
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <button
                key={item.name}
                className={`nav-item ${
                  activePage === item.name ? "active" : ""
                }`}
                onClick={() => setActivePage(item.name)}
              >
                <Icon size={19} />
                <span>{item.name}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="status-dot"></div>
          <span>Platform status: Local</span>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="breadcrumb">
            <Menu size={19} />
            <span>Workspace</span>
            <span>/</span>
            <strong>{activePage}</strong>
          </div>

          <div className="top-actions">
            <button
              className="icon-button"
              aria-label="Search"
            >
              <Search size={19} />
            </button>

            <button
              className="icon-button"
              aria-label="Notifications"
            >
              <Bell size={19} />
            </button>

            <div className="avatar">A</div>
          </div>
        </header>

        <section className="content">
          {activePage === "Dashboard" ? (
            <>
              <div className="page-heading">
                <div>
                  <p className="eyebrow">OVERVIEW</p>

                  <h1>Dashboard</h1>

                  <p className="subtitle">
                    Monitor and manage your developer platform.
                  </p>
                </div>

                <div
                  className="connection-status"
                  style={{
                    backgroundColor: error
                      ? "#fee2e2"
                      : stats
                        ? "#dcfce7"
                        : "#fef3c7",
                    color: error
                      ? "#991b1b"
                      : stats
                        ? "#15803d"
                        : "#b45309",
                  }}
                >
                  <span
                    className="status-dot"
                    style={{
                      backgroundColor: error
                        ? "#dc2626"
                        : stats
                          ? "#22c55e"
                          : "#f59e0b",
                    }}
                  ></span>

                  {error
                    ? "Backend disconnected"
                    : stats
                      ? "Backend connected"
                      : "Connecting..."}
                </div>
              </div>

              {error && (
                <div className="error-message">
                  Backend connection failed: {error}
                </div>
              )}

              <div className="stats-grid">
                {cards.map((card) => {
                  const Icon = card.icon;

                  return (
                    <div
                      className="stat-card"
                      key={card.title}
                    >
                      <div
                        className={`stat-icon ${card.className}`}
                      >
                        <Icon size={21} />
                      </div>

                      <p>{card.title}</p>

                      <h2>{error ? "--" : card.value}</h2>
                    </div>
                  );
                })}
              </div>

              <div className="section-grid">
                <section className="panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Platform Modules</h3>

                      <p>Available platform capabilities</p>
                    </div>
                  </div>

                  <div className="module-list">
                    {navigation.slice(1).map((item) => {
                      const Icon = item.icon;

                      return (
                        <button
                          className="module-item"
                          key={item.name}
                          onClick={() =>
                            setActivePage(item.name)
                          }
                        >
                          <Icon size={20} />

                          <span>{item.name}</span>

                          <span className="arrow">→</span>
                        </button>
                      );
                    })}
                  </div>
                </section>

                <section className="panel activity-panel">
                  <div className="panel-heading">
                    <div>
                      <h3>Recent Activity</h3>

                      <p>Latest platform executions</p>
                    </div>
                  </div>

                  <div className="empty-state">
                    <History size={32} />

                    <h4>Execution History</h4>

                    <p>
                      View your pipeline and infrastructure
                      executions, job statuses and logs.
                    </p>

                    <button
                      className="primary-button"
                      onClick={() =>
                        setActivePage("Execution History")
                      }
                    >
                      View Executions
                    </button>
                  </div>
                </section>
              </div>
            </>
          ) : activePage === "Pipeline Manager" ? (<PipelineManager />) : activePage === "Execution History" ? (
            <HistoryPage />
          ) : activePage === "Execution History" ? (
  <HistoryPage />
) : activePage === "Infrastructure" ? (
  <InfrastructureManager />
) : (
  <div className="placeholder-page">
              <p className="eyebrow">DEVSPHERE MODULE</p>

              <h1>{activePage}</h1>

              <p>
                This module is not implemented yet.
                Its backend and frontend functionality
                will be added in the upcoming phases.
              </p>

              <button
                onClick={() => setActivePage("Dashboard")}
              >
                Back to Dashboard
              </button>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

export default App;

