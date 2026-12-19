import { useEffect, useState } from "react";
import { Car } from "lucide-react";
import { useAuth } from "../../shared/auth";
import { api } from "../../shared/api";
import { Button } from "../../shared/ui/Button";
import { Card } from "../../shared/ui/Card";

export default function LoginPage() {
  const { login } = useAuth();
  const [phone, setPhone] = useState("9000000002");
  const [otp, setOtp] = useState("1234");
  const [error, setError] = useState("");
  const [demoUsers, setDemoUsers] = useState([]);

  useEffect(() => {
    api.get("/accounts/demo-users").then((r) => setDemoUsers(r.data)).catch(() => {});
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    try {
      await login(phone, otp);
    } catch (err) {
      setError(err.response?.data?.detail || "Login failed");
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 p-4">
      <div className="w-full max-w-md space-y-4">
        <div className="text-center">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-2xl bg-indigo-600 text-white mb-2">
            <Car className="w-6 h-6" />
          </div>
          <h1 className="text-2xl font-bold text-slate-900">FirstGear Ops</h1>
          <p className="text-sm text-slate-500">Pune Driving School Management</p>
        </div>

        <Card>
          <form onSubmit={handleSubmit} className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Phone Number</label>
              <input
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                placeholder="10-digit phone"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">OTP (Demo: 1234)</label>
              <input
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                required
              />
            </div>
            {error && <div className="text-xs text-rose-600">{error}</div>}
            <Button type="submit" className="w-full">Sign In</Button>
          </form>
        </Card>

        {demoUsers.length > 0 && (
          <Card title="Quick Demo Personas (OTP: 1234)">
            <div className="grid grid-cols-1 gap-2">
              {demoUsers.map((u) => (
                <button
                  key={u.id}
                  type="button"
                  onClick={() => login(u.phone, "1234")}
                  className="flex items-center justify-between px-3 py-2 rounded-lg border border-slate-200 hover:bg-indigo-50 text-left text-xs"
                >
                  <span className="font-medium text-slate-800">{u.name}</span>
                  <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-600 uppercase">{u.role}</span>
                </button>
              ))}
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
