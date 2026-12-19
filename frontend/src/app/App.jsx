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
        <div className="min-h-screen flex items-center justify-center bg-slate-50 p-6">
          <div className="bg-white border border-slate-200 rounded-2xl p-6 max-w-sm text-center space-y-3 shadow-sm">
            <h2 className="text-lg font-bold text-slate-900">Something went wrong</h2>
            <p className="text-sm text-slate-500">We ran into an unexpected issue displaying this page.</p>
            <button
              onClick={() => window.location.reload()}
              className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700"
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
      <button onClick={() => setOpen((o) => !o)} className="relative p-2 rounded-lg hover:bg-slate-100">
        <Bell className="w-5 h-5 text-slate-700" />
        {unread > 0 && (
          <span className="absolute -top-0.5 -right-0.5 bg-rose-600 text-white text-[10px] font-bold px-1.5 rounded-full">
            {unread}
          </span>
        )}
      </button>
      {open && (
        <div className="absolute right-0 mt-2 w-80 bg-white border border-slate-200 rounded-xl shadow-lg p-3 z-50 max-h-80 overflow-y-auto">
          <div className="text-xs font-semibold text-slate-500 uppercase mb-2">Alerts</div>
          {alerts.length === 0 && <div className="text-sm text-slate-400">No alerts</div>}
          <div className="space-y-2">
            {alerts.slice(0, 10).map((a) => (
              <div key={a.id} className="text-xs p-2 rounded-lg bg-slate-50 border border-slate-100">
                <div className="text-slate-800">{a.body}</div>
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

  if (loading) return <div className="p-8 text-center text-slate-500">Loading...</div>;
  if (!user) return <LoginPage />;

  const visibleNav = nav.filter((n) => !n.roles || n.roles.includes(user.role));
  const isSidebar = ["staff", "owner"].includes(user.role);

  return (
    <div className="min-h-screen flex flex-col md:flex-row">
      {isSidebar && (
        <aside className="hidden md:flex md:w-60 flex-col bg-[#1F2328] text-[#D9D5CC] p-4 border-r border-[#2B3037]">
          <div className="flex items-center gap-2.5 font-semibold text-base text-white mb-6 pb-4 border-b border-[#2B3037]">
            <Car className="w-5 h-5 text-[#C9A96A]" />
            <span>FirstGear Ops</span>
          </div>
          <nav className="flex-1 space-y-1">
            {visibleNav.map((item) => {
              const active = loc.pathname.startsWith(item.path);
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
          <button
            onClick={logout}
            className="flex items-center gap-2 text-xs text-[#8B857A] hover:text-white pt-4 border-t border-[#2B3037]"
          >
            <LogOut className="w-4 h-4" /> Sign out ({user.name})
          </button>
        </aside>
      )}

      <div className="flex-1 flex flex-col min-w-0 bg-[#F5F3EE]">
        <header className="h-14 bg-white border-b border-[#D9D5CC] px-4 sm:px-6 flex items-center justify-between">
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
              className={`text-xs font-medium text-[#4B5058] hover:text-[#1F2328] ${isSidebar ? "md:hidden" : ""}`}
            >
              Logout
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-6 pb-20 md:pb-6 max-w-[1400px] w-full mx-auto">
          <Routes>
            {routes
              .filter((r) => !r.roles || r.roles.includes(user.role))
              .map((r) => (
                <Route key={r.path} path={r.path} element={r.element} />
              ))}
            <Route path="*" element={<Navigate to={visibleNav[0]?.path || "/"} replace />} />
          </Routes>
        </main>

        <nav className="md:hidden fixed bottom-0 inset-x-0 bg-white border-t border-slate-200 flex justify-around py-2 z-40">
          {visibleNav.slice(0, 5).map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className={`text-xs font-medium px-2 py-1 ${
                loc.pathname.startsWith(item.path) ? "text-indigo-600" : "text-slate-500"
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
