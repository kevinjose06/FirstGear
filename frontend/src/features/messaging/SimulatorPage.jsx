import { useEffect, useState } from "react";
import { PhoneIncoming, Send } from "lucide-react";
import { api } from "../../shared/api";
import { Button } from "../../shared/ui/Button";
import { Card } from "../../shared/ui/Card";

export default function SimulatorPage() {
  const [phones, setPhones] = useState([]);
  const [selectedPhone, setSelectedPhone] = useState("");
  const [thread, setThread] = useState([]);
  const [text, setText] = useState("");
  const [missedName, setMissedName] = useState("Riya Sharma");
  const [missedPhone, setMissedPhone] = useState("9899001122");

  async function loadPhones() {
    const res = await api.get("/messaging/phones");
    setPhones(res.data);
    if (!selectedPhone && res.data.length > 0) {
      setSelectedPhone(res.data[0].phone);
    }
  }

  async function loadThread(phone) {
    if (!phone) return;
    const res = await api.get(`/messaging/thread/${encodeURIComponent(phone)}`);
    setThread(res.data);
  }

  useEffect(() => {
    loadPhones();
  }, []);

  useEffect(() => {
    loadThread(selectedPhone);
  }, [selectedPhone]);

  async function handleSend(e) {
    e.preventDefault();
    if (!text.trim() || !selectedPhone) return;
    await api.post("/messaging/simulator/send", { phone: selectedPhone, text });
    setText("");
    loadThread(selectedPhone);
  }

  async function handleMissedCall() {
    await api.post("/learners/enquiries", {
      name: missedName || "Walk-in Caller",
      phone: missedPhone,
      source: "call",
      vehicle_interest: "car",
      notes: "Missed call captured via WhatsApp Simulator",
    });
    await loadPhones();
    setSelectedPhone(missedPhone);
    await loadThread(missedPhone);
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
      <div className="space-y-4">
        <Card title="Select Learner Phone">
          <select
            value={selectedPhone}
            onChange={(e) => setSelectedPhone(e.target.value)}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {phones.map((p) => (
              <option key={p.phone} value={p.phone}>
                {p.name} ({p.code}) — {p.phone}
              </option>
            ))}
          </select>
        </Card>

        <Card title="Simulate Missed Call">
          <div className="space-y-2">
            <input
              value={missedName}
              onChange={(e) => setMissedName(e.target.value)}
              placeholder="Caller name"
              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
            <input
              value={missedPhone}
              onChange={(e) => setMissedPhone(e.target.value)}
              placeholder="Caller phone"
              className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
            <Button onClick={handleMissedCall} className="w-full gap-2">
              <PhoneIncoming className="w-4 h-4" /> Trigger Missed Call Enquiry
            </Button>
          </div>
        </Card>
      </div>

      <div className="lg:col-span-2 flex justify-center">
        <div className="w-full max-w-md bg-slate-900 rounded-[2rem] p-3 shadow-xl border-4 border-slate-800">
          <div className="bg-[#e5ddd5] rounded-[1.5rem] overflow-hidden flex flex-col h-[540px]">
            <div className="bg-emerald-700 text-white px-4 py-3 flex items-center justify-between">
              <div>
                <div className="font-semibold text-sm">FirstGear Driving School</div>
                <div className="text-[11px] text-emerald-100">WhatsApp Simulator • {selectedPhone}</div>
              </div>
              <button onClick={() => loadThread(selectedPhone)} className="text-xs underline text-emerald-100">
                Refresh
              </button>
            </div>

            <div className="flex-1 p-3 overflow-y-auto space-y-2">
              {thread.length === 0 && (
                <div className="text-center text-xs text-slate-500 mt-10">No messages yet for this phone.</div>
              )}
              {thread.map((m) => (
                <div
                  key={m.id}
                  className={`max-w-[82%] rounded-xl px-3 py-2 text-xs shadow-sm ${
                    m.direction === "in"
                      ? "ml-auto bg-emerald-100 text-slate-900 rounded-br-none"
                      : "mr-auto bg-white text-slate-800 rounded-bl-none"
                  }`}
                >
                  <div className="whitespace-pre-wrap">{m.body}</div>
                  <div className="text-[10px] text-slate-400 mt-1 text-right">
                    {m.template_key} • {m.target}
                  </div>
                </div>
              ))}
            </div>

            <form onSubmit={handleSend} className="bg-slate-100 p-2 flex gap-2 border-t">
              <input
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Type YES, CANCEL, or a message..."
                className="flex-1 rounded-full border border-slate-300 px-3 py-1.5 text-xs bg-white"
              />
              <button
                type="submit"
                className="bg-emerald-600 text-white rounded-full p-2 hover:bg-emerald-700"
                title="Send"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
