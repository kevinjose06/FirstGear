import { useEffect, useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import { api } from "../../shared/api";
import { Card } from "../../shared/ui/Card";
import { Badge } from "../../shared/ui/Badge";
import { Button } from "../../shared/ui/Button";

export default function BillingPage() {
  const [invoices, setInvoices] = useState([]);
  const [selected, setSelected] = useState(null);
  const [payAmount, setPayAmount] = useState("");
  const [payMode, setPayMode] = useState("upi");

  async function load() {
    const res = await api.get("/billing/invoices");
    setInvoices(res.data);
  }

  useEffect(() => {
    load();
  }, []);

  async function openDetail(id) {
    const res = await api.get(`/billing/invoices/${id}`);
    setSelected(res.data);
    const bal = res.data.invoice.total - res.data.invoice.paid_amount;
    setPayAmount(String(Math.max(0, bal)));
  }

  async function recordPayment(e) {
    e.preventDefault();
    if (!selected) return;
    await api.post("/billing/payments", {
      invoice_id: selected.invoice.id,
      amount: Number(payAmount),
      mode: payMode,
    });
    await load();
    await openDetail(selected.invoice.id);
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
      <div className="lg:col-span-2">
        <Card title={`Invoices (${invoices.length})`}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs text-slate-500 border-b">
                  <th className="py-2">Invoice #</th>
                  <th>Total</th>
                  <th>Paid</th>
                  <th>Balance</th>
                  <th>Status</th>
                  <th></th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {invoices.slice(0, 40).map((inv) => {
                  const bal = Math.max(0, inv.total - inv.paid_amount);
                  return (
                    <tr key={inv.id} className="hover:bg-slate-50">
                      <td className="py-2 font-mono text-xs">{inv.number}</td>
                      <td>₹{inv.total}</td>
                      <td>₹{inv.paid_amount}</td>
                      <td className="font-medium">₹{bal}</td>
                      <td>
                        <Badge color={inv.status === "paid" ? "green" : inv.status === "partial" ? "amber" : "red"}>
                          {inv.status}
                        </Badge>
                      </td>
                      <td className="text-right">
                        <Button variant="secondary" onClick={() => openDetail(inv.id)}>View</Button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      <div>
        {selected ? (
          <Card title={`Invoice ${selected.invoice.number}`}>
            <div className="space-y-3 text-sm">
              <div className="space-y-1 border-b pb-2">
                {selected.lines.map((l) => (
                  <div key={l.id} className="flex justify-between text-xs">
                    <span>{l.description}</span>
                    <span>₹{l.amount}</span>
                  </div>
                ))}
              </div>
              <div className="text-xs text-slate-500 flex justify-between">
                <span>Taxable: ₹{selected.invoice.taxable_total}</span>
                <span>GST: ₹{selected.invoice.gst_total}</span>
              </div>
              <div className="font-semibold flex justify-between">
                <span>Balance Due</span>
                <span>₹{Math.max(0, selected.invoice.total - selected.invoice.paid_amount)}</span>
              </div>

              {selected.invoice.status !== "paid" && (
                <>
                  <div className="flex justify-center py-2 bg-slate-50 rounded-lg">
                    <QRCodeSVG
                      value={`upi://pay?pa=firstgear@upi&pn=FirstGear&am=${Math.max(0, selected.invoice.total - selected.invoice.paid_amount)}`}
                      size={110}
                    />
                  </div>
                  <form onSubmit={recordPayment} className="space-y-2">
                    <input
                      type="number"
                      value={payAmount}
                      onChange={(e) => setPayAmount(e.target.value)}
                      className="w-full rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
                      required
                    />
                    <select
                      value={payMode}
                      onChange={(e) => setPayMode(e.target.value)}
                      className="w-full rounded-lg border border-[#CFCABF] px-3 py-1.5 text-sm"
                    >
                      <option value="upi">UPI</option>
                      <option value="cash">Cash</option>
                      <option value="card">Card</option>
                    </select>
                    <Button type="submit" className="w-full">Record Payment</Button>
                  </form>
                </>
              )}
            </div>
          </Card>
        ) : (
          <Card title="Invoice Details">
            <div className="text-sm text-slate-400">Select an invoice to view GST breakdown and record payment.</div>
          </Card>
        )}
      </div>
    </div>
  );
}
