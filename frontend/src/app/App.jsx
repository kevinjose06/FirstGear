import { useEffect, useState } from "react";
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { Bell, LogOut, Car } from "lucide-react";
import { AuthProvider, useAuth } from "../shared/auth";
import { api } from "../shared/api";
import { routes, nav } from "./registry";
import LoginPage from "../features/auth/LoginPage";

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
        <aside className="hidden md:flex md:w-60 flex-col bg-slate-900 text-white p-4">
          <div className="flex items-center gap-2 font-bold text-lg mb-6">
            <Car className="w-6 h-6 text-indigo-400" />
            <span>FirstGear Ops</span>
          </div>
          <nav className="flex-1 space-y-1">
            {visibleNav.map((item) => (
              <Link
                key={item.path}
                to={item.path}
                className={`block px-3 py-2 rounded-lg text-sm ${
                  loc.pathname.startsWith(item.path) ? "bg-indigo-600 text-white" : "text-slate-300 hover:bg-slate-800"
                }`}
              >
                {item.label}
              </Link>
            ))}
          </nav>
          <button onClick={logout} className="flex items-center gap-2 text-xs text-slate-400 hover:text-white pt-4 border-t border-slate-800">
            <LogOut className="w-4 h-4" /> Sign out ({user.name})
          </button>
        </aside>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-slate-200 px-4 py-3 flex items-center justify-between">
          <div className="font-semibold text-slate-800 flex items-center gap-2">
            <span className="md:hidden font-bold text-indigo-600">FirstGear</span>
            <span className="text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-600 uppercase">{user.role}</span>
          </div>
          <div className="flex items-center gap-3">
            <AlertsBell />
            <button
              onClick={logout}
              className={`text-xs text-slate-500 hover:text-slate-800 ${isSidebar ? "md:hidden" : ""}`}
            >
              Logout
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-6 pb-20 md:pb-6 max-w-6xl w-full mx-auto">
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
    <AuthProvider>
      <BrowserRouter>
        <Shell />
      </BrowserRouter>
    </AuthProvider>
  );
}
