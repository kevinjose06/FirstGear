import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search } from "lucide-react";
import { api } from "../../shared/api";
import { Card } from "../../shared/ui/Card";
import { Badge } from "../../shared/ui/Badge";
import { Button } from "../../shared/ui/Button";

export default function LearnersPage() {
  const nav = useNavigate();
  const [q, setQ] = useState("");
  const [items, setItems] = useState([]);

  useEffect(() => {
    const t = setTimeout(() => {
      api.get(`/learners/learners/search?q=${encodeURIComponent(q)}`).then((r) => setItems(r.data));
    }, 150);
    return () => clearTimeout(t);
  }, [q]);

  return (
    <div className="space-y-4">
      <Card>
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search by name, phone, or code (e.g. FG-0001 or 98)..."
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-[#CFCABF] text-sm"
          />
        </div>
      </Card>

      <Card title={`Learners (${items.length})`}>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500 border-b">
                <th className="py-2">Code</th>
                <th>Name</th>
                <th>Phone</th>
                <th>Vehicle</th>
                <th>LL</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {items.map((l) => (
                <tr key={l.id} className="hover:bg-slate-50">
                  <td className="py-2 font-mono text-xs">{l.code}</td>
                  <td className="font-medium">{l.name}</td>
                  <td>{l.phone}</td>
                  <td className="capitalize">{l.vehicle_interest}</td>
                  <td>{l.has_ll ? <Badge color="green">Yes</Badge> : <Badge>No</Badge>}</td>
                  <td>
                    <Badge color={l.status === "active" ? "indigo" : l.status === "completed" ? "green" : "amber"}>
                      {l.status}
                    </Badge>
                  </td>
                  <td className="text-right space-x-2">
                    <Button variant="secondary" onClick={() => nav(`/learners/${l.id}`)}>
                      Profile
                    </Button>
                    {["enrolled", "active", "completed"].includes(l.status) ? (
                      <Button disabled title="Already enrolled">
                        Enrolled
                      </Button>
                    ) : (
                      <Button onClick={() => nav(`/enroll/${l.id}`)}>Enroll</Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
