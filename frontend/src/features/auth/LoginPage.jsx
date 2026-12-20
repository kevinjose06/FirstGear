import { useEffect, useState } from "react";
import { Car, Phone, Mail, MapPin, ChevronDown, ChevronUp, ArrowRight } from "lucide-react";
import { useAuth } from "../../shared/auth";
import { api } from "../../shared/api";
import { showToast } from "../../shared/toast";
import { Button } from "../../shared/ui/Button";

export default function LoginPage() {
  const { login } = useAuth();
  const [phone, setPhone] = useState("9000000002");
  const [otp, setOtp] = useState("1234");
  const [error, setError] = useState("");
  const [demoUsers, setDemoUsers] = useState([]);
  const [showDemo, setShowDemo] = useState(false);
  const [showEnquiry, setShowEnquiry] = useState(false);
  const [enq, setEnq] = useState({ name: "", phone: "", vehicle_interest: "car", area: "" });
  const [enqSent, setEnqSent] = useState(false);

  useEffect(() => {
    api.get("/accounts/demo-users").then((r) => setDemoUsers(r.data)).catch(() => {});
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    try {
      await login(phone, otp);
    } catch (err) {
      setError(err.response?.data?.detail || "Invalid phone number or OTP.");
    }
  }

  async function submitPublicEnquiry(e) {
    e.preventDefault();
    await api.post("/learners/enquiries", { ...enq, source: "web" });
    setEnq({ name: "", phone: "", vehicle_interest: "car", area: "" });
    setEnqSent(true);
    showToast("Enquiry submitted. Our coordinator will contact you shortly.", "success");
  }

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-[#F5F3EE]">
      {/* Left Dark Graphite Column — centered logo, minimal contact footer */}
      <div className="lg:col-span-5 bg-[#1F2328] text-[#D9D5CC] p-8 lg:p-12 flex flex-col justify-between border-r border-[#2B3037] min-h-[260px] lg:min-h-screen">
        <div className="hidden lg:block" />

        <div className="flex flex-col items-center text-center my-auto py-8">
          <div className="w-14 h-14 rounded bg-[#2B3037] border border-[#3D4650] flex items-center justify-center mb-4">
            <Car className="w-7 h-7 text-[#C9A96A]" />
          </div>
          <h1 className="text-2xl font-semibold text-white tracking-tight">FirstGear Ops</h1>
          <p className="text-sm text-[#8B857A] mt-1">Pune Driving School Management</p>
        </div>

        <div className="pt-6 border-t border-[#2B3037] flex flex-wrap items-center justify-center gap-x-5 gap-y-2 text-xs text-[#8B857A]">
          <span className="inline-flex items-center gap-1.5 font-mono">
            <Phone className="w-3.5 h-3.5 text-[#C9A96A]" /> +91 98230 45120
          </span>
          <span className="inline-flex items-center gap-1.5">
            <Mail className="w-3.5 h-3.5 text-[#C9A96A]" /> hello@firstgeardrive.in
          </span>
          <span className="inline-flex items-center gap-1.5">
            <MapPin className="w-3.5 h-3.5 text-[#C9A96A]" /> Kothrud, Pune
          </span>
        </div>
      </div>

      {/* Right Warm Stone Column — minimal centered Sign In + collapsible sections */}
      <div className="lg:col-span-7 p-6 sm:p-10 lg:p-12 flex items-center justify-center">
        <div className="w-full max-w-md space-y-5">
          {/* Minimal Sign In */}
          <div className="bg-white rounded border border-[#D9D5CC] p-7">
            <div className="mb-6">
              <h2 className="text-xl font-semibold text-[#1A1D21]">Sign in</h2>
              <p className="text-sm text-[#6B7078] mt-1">Enter your registered mobile number and OTP.</p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-[#4B5058] mb-1.5">Mobile number</label>
                <input
                  type="tel"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  className="w-full rounded border border-[#CFCABF] bg-white px-3 py-2.5 text-sm font-mono tabular-nums focus:border-[#8A6A2E] focus:outline-none focus:ring-1 focus:ring-[#8A6A2E]"
                  placeholder="98220 00000"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-[#4B5058] mb-1.5">
                  One-time password <span className="text-[#8B857A] font-normal">(demo: 1234)</span>
                </label>
                <input
                  type="text"
                  value={otp}
                  onChange={(e) => setOtp(e.target.value)}
                  className="w-full rounded border border-[#CFCABF] bg-white px-3 py-2.5 text-sm font-mono tabular-nums focus:border-[#8A6A2E] focus:outline-none focus:ring-1 focus:ring-[#8A6A2E]"
                  placeholder="1234"
                  required
                />
              </div>
              {error && (
                <div className="text-xs text-[#A32A2A] border border-[#A32A2A] rounded px-3 py-2">
                  {error}
                </div>
              )}
              <Button type="submit" className="w-full py-2.5">
                Sign in
              </Button>
            </form>
          </div>

          {/* Collapsible Demo Accounts */}
          <div className="bg-white rounded border border-[#D9D5CC]">
            <button
              type="button"
              onClick={() => setShowDemo((v) => !v)}
              className="w-full px-5 py-3 flex items-center justify-between text-xs font-medium text-[#4B5058] hover:bg-[#EFECE5] transition-colors"
            >
              <span>Quick demo accounts</span>
              {showDemo ? <ChevronUp className="w-4 h-4 text-[#6B7078]" /> : <ChevronDown className="w-4 h-4 text-[#6B7078]" />}
            </button>
            {showDemo && (
              <div className="px-5 pb-4 pt-1 border-t border-[#E7E3DA] space-y-1.5">
                {demoUsers.map((u) => (
                  <button
                    key={u.id}
                    type="button"
                    onClick={() => login(u.phone, "1234")}
                    className="w-full flex items-center justify-between px-3 py-2 rounded border border-[#D9D5CC] bg-white hover:bg-[#EFECE5] text-left text-xs transition-colors"
                  >
                    <span className="font-medium text-[#1A1D21] truncate pr-2">{u.name}</span>
                    <span className="px-2 py-0.5 rounded-sm bg-[#F0EEE8] border border-[#D9D5CC] text-[#4B5058] text-[10px] font-medium capitalize shrink-0">
                      {u.role}
                    </span>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Collapsible New Learner Enquiry */}
          <div className="bg-white rounded border border-[#D9D5CC]">
            <button
              type="button"
              onClick={() => setShowEnquiry((v) => !v)}
              className="w-full px-5 py-3 flex items-center justify-between text-xs font-medium text-[#8A6A2E] hover:bg-[#EFECE5] transition-colors"
            >
              <span>New learner? Submit an enquiry</span>
              {showEnquiry ? <ChevronUp className="w-4 h-4 text-[#8A6A2E]" /> : <ChevronDown className="w-4 h-4 text-[#8A6A2E]" />}
            </button>
            {showEnquiry && (
              <div className="px-5 pb-5 pt-3 border-t border-[#E7E3DA]">
                {enqSent && (
                  <div className="mb-3 text-xs text-[#2F6B52] border border-[#2F6B52] rounded px-3 py-2">
                    Enquiry registered. Our coordinator will contact you shortly.
                  </div>
                )}
                <form onSubmit={submitPublicEnquiry} className="space-y-3">
                  <div>
                    <label className="block text-xs font-medium text-[#4B5058] mb-1">Full name</label>
                    <input
                      value={enq.name}
                      onChange={(e) => setEnq({ ...enq, name: e.target.value })}
                      placeholder="e.g. Neha Kulkarni"
                      required
                      className="w-full rounded border border-[#CFCABF] bg-white px-3 py-2 text-sm focus:border-[#8A6A2E] focus:outline-none"
                    />
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-medium text-[#4B5058] mb-1">Mobile number</label>
                      <input
                        value={enq.phone}
                        onChange={(e) => setEnq({ ...enq, phone: e.target.value })}
                        placeholder="10-digit mobile"
                        required
                        className="w-full rounded border border-[#CFCABF] bg-white px-3 py-2 text-sm font-mono tabular-nums focus:border-[#8A6A2E] focus:outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-[#4B5058] mb-1">Preferred area</label>
                      <input
                        value={enq.area}
                        onChange={(e) => setEnq({ ...enq, area: e.target.value })}
                        placeholder="e.g. Kothrud"
                        className="w-full rounded border border-[#CFCABF] bg-white px-3 py-2 text-sm focus:border-[#8A6A2E] focus:outline-none"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-[#4B5058] mb-1">Course interest</label>
                    <select
                      value={enq.vehicle_interest}
                      onChange={(e) => setEnq({ ...enq, vehicle_interest: e.target.value })}
                      className="w-full rounded border border-[#CFCABF] bg-white px-3 py-2 text-sm focus:border-[#8A6A2E] focus:outline-none"
                    >
                      <option value="scooter">Two-Wheeler (₹3,500)</option>
                      <option value="car">Car Learner (₹7,500)</option>
                      <option value="car_licence">Car + Licence (₹10,500)</option>
                      <option value="refresher">Refresher (₹700 / lesson)</option>
                    </select>
                  </div>
                  <div className="flex justify-end pt-1">
                    <Button type="submit" variant="accent" className="gap-1.5">
                      Submit enquiry <ArrowRight className="w-4 h-4" />
                    </Button>
                  </div>
                </form>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
