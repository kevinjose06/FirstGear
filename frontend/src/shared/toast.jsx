import { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, X } from "lucide-react";

const listeners = new Set();

export function showToast(message, type = "error") {
  const item = { id: Date.now() + Math.random(), message, type };
  listeners.forEach((fn) => fn(item));
}

export function ToastContainer() {
  const [items, setItems] = useState([]);

  useEffect(() => {
    const handler = (item) => {
      setItems((prev) => [...prev.slice(-3), item]);
      setTimeout(() => {
        setItems((prev) => prev.filter((x) => x.id !== item.id));
      }, 4500);
    };
    listeners.add(handler);
    return () => listeners.delete(handler);
  }, []);

  if (items.length === 0) return null;

  return (
    <div className="fixed top-4 right-4 z-[100] space-y-2 max-w-sm w-full pointer-events-none px-4 sm:px-0">
      {items.map((t) => (
        <div
          key={t.id}
          className={`pointer-events-auto flex items-start gap-2.5 p-3 rounded bg-white shadow-[0_4px_16px_rgba(31,35,40,0.08)] border text-sm ${
            t.type === "error" ? "border-[#A32A2A] text-[#1A1D21]" : "border-[#2F6B52] text-[#1A1D21]"
          }`}
        >
          {t.type === "error" ? (
            <AlertCircle className="w-4 h-4 text-[#A32A2A] shrink-0 mt-0.5" />
          ) : (
            <CheckCircle2 className="w-4 h-4 text-[#2F6B52] shrink-0 mt-0.5" />
          )}
          <span className="flex-1 text-xs leading-relaxed">{t.message}</span>
          <button
            onClick={() => setItems((prev) => prev.filter((x) => x.id !== t.id))}
            className="text-[#6B7078] hover:text-[#1A1D21]"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      ))}
    </div>
  );
}
