import { Component, useEffect, useState } from "react";
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { Bell, LogOut, Car } from "lucide-react";
import { AuthProvider, useAuth } from "../shared/auth";
import { api } from "../shared/api";
import { ToastContainer } from "../shared/toast";
import { routes, nav } from "./registry";
import LoginPage from "../features/auth/LoginPage";

class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }
  static getDerivedStateFromError() {
    return { hasError: true };
  }
  componentDidCatch() {
    // Keep browser console free of technical stack traces
  }
  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-[#F5F3EE] p-6">
          <div className="bg-white border border-[#D9D5CC] rounded p-6 max-w-sm text-center space-y-3">
            <h2 className="text-lg font-semibold text-[#1A1D21]">Something went wrong</h2>
            <p className="text-sm text-[#6B7078]">We ran into an unexpected issue displaying this page.</p>
            <button
              onClick={() => window.location.reload()}
              className="px-4 py-2 rounded bg-[#1F2328] text-white text-sm font-medium hover:bg-[#3D4650]"
            >
              Refresh Page
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

function AlertsBell() {
  const { user } = useAuth();
  const [alerts, setAlerts] = useState([]);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!user || !["staff", "owner"].includes(user.role)) return;
    api.get("/messaging/alerts").then((r) => setAlerts(r.data)).catch(() => {});
  }, [user]);

  if (!user || !["staff", "owner"].includes(user.role)) return null;
  const unread = alerts.filter((a) => !a.read_at).length;

  return (
    <div className="relative">
      <button onClick={() => setOpen((o) => !o)} className="relative p-2 rounded hover:bg-[#EFECE5]">
        <Bell className="w-5 h-5 text-[#1F2328]" />
        {unread > 0 && (
          <span className="absolute -top-0.5 -right-0.5 bg-[#A32A2A] text-white text-[10px] font-semibold px-1.5 rounded-full tabular-nums">
            {unread}
          </span>
        )}
      </button>
      {open && (
        <div className="absolute right-0 mt-2 w-80 bg-white border border-[#D9D5CC] rounded shadow-[0_4px_16px_rgba(31,35,40,0.08)] p-3 z-50 max-h-80 overflow-y-auto">
          <div className="text-xs font-semibold text-[#6B7078] uppercase tracking-wider mb-2">Alerts</div>
          {alerts.length === 0 && <div className="text-sm text-[#8B857A]">No alerts</div>}
          <div className="space-y-2">
            {alerts.slice(0, 10).map((a) => (
              <div key={a.id} className="text-xs p-2 rounded bg-[#F5F3EE] border border-[#E7E3DA]">
                <div className="text-[#1A1D21]">{a.body}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function Shell() {
  const { user, loading, logout } = useAuth();
  const loc = useLocation();

  if (loading) return <div className="p-8 text-center text-[#6B7078]">Loading...</div>;
  if (!user) return <LoginPage />;

  const visibleNav = nav.filter((n) => !n.roles || n.roles.includes(user.role));
  const isSidebar = ["staff", "owner", "learner", "parent"].includes(user.role);

  const defaultHomeByRole = {
    owner: "/dashboard",
    staff: "/enquiries",
    instructor: "/instructor/today",
    learner: "/home",
    parent: "/home",
  };
  const homePath = defaultHomeByRole[user.role] || visibleNav[0]?.path || "/";

  return (
    <div className="h-screen overflow-hidden flex flex-col md:flex-row">
      {isSidebar && (
        <aside className="hidden md:flex md:w-60 shrink-0 flex-col bg-[#1F2328] text-[#D9D5CC] p-4 border-r border-[#2B3037] h-screen overflow-y-auto">
          <div className="flex items-center gap-2.5 font-semibold text-base text-white mb-6 pb-4 border-b border-[#2B3037]">
            <Car className="w-5 h-5 text-[#C9A96A]" />
            <span>FirstGear Ops</span>
          </div>
          <nav className="flex-1 space-y-1">
            {visibleNav.map((item) => {
              const active = item.path.includes("?")
                ? `${loc.pathname}${loc.search}` === item.path
                : item.path === "/home"
                  ? loc.pathname === "/home" && !loc.search
                  : loc.pathname.startsWith(item.path);
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`block px-3 py-2 rounded text-sm transition-colors ${
                    active
                      ? "bg-[#2B3037] text-white border-l-2 border-[#8A6A2E] font-medium"
                      : "text-[#D9D5CC] hover:bg-[#272C32] hover:text-white"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
          <div className="pt-4 border-t border-[#2B3037] text-xs text-[#8B857A] truncate">
            {user.name}
          </div>
        </aside>
      )}

      <div className="flex-1 flex flex-col min-w-0 min-h-0 h-screen bg-[#F5F3EE]">
        <header className="h-14 shrink-0 bg-white border-b border-[#D9D5CC] px-4 sm:px-6 flex items-center justify-between">
          <div className="font-semibold text-[#1A1D21] flex items-center gap-2.5">
            <span className="md:hidden font-bold text-[#1F2328]">FirstGear Ops</span>
            <span className="text-[11px] font-medium px-2 py-0.5 rounded-sm bg-[#F0EEE8] border border-[#D9D5CC] text-[#4B5058] uppercase tracking-wider">
              {user.role}
            </span>
          </div>
          <div className="flex items-center gap-3">
            <AlertsBell />
            <button
              onClick={logout}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded border border-[#D9D5CC] bg-white text-xs font-medium text-[#4B5058] hover:bg-[#EFECE5] hover:text-[#1F2328] transition-colors"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span>Sign out</span>
            </button>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-4 md:p-6 pb-20 md:pb-6">
          <div className="max-w-[1400px] w-full mx-auto">
            <Routes>
              {routes
                .filter((r) => !r.roles || r.roles.includes(user.role))
                .map((r) => (
                  <Route key={r.path} path={r.path} element={r.element} />
                ))}
              <Route path="*" element={<Navigate to={homePath} replace />} />
            </Routes>
          </div>
        </main>

        <nav className="md:hidden fixed bottom-0 inset-x-0 bg-white border-t border-[#D9D5CC] flex justify-around py-2 z-40">
          {visibleNav.slice(0, 5).map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className={`text-xs font-medium px-2 py-1 ${
                loc.pathname.startsWith(item.path) ? "text-[#8A6A2E]" : "text-[#6B7078]"
              }`}
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
          <ToastContainer />
          <Shell />
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  );
}
