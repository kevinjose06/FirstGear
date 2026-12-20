import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from app.main import app
from app.modules.billing.logic import compute_payout, format_invoice_number, split_inclusive_gst
import seed.run_all as seeder

def test_billing_logic():
    taxable, cgst, sgst = split_inclusive_gst(7500, 18)
    assert taxable + cgst + sgst == 7500
    assert cgst > 0 and sgst > 0
    assert format_invoice_number(5) == "FG-2026-0005"
    assert compute_payout(10, 350) == 3500

def test_dev4_billing_and_dashboard():
    seeder.main()
    with TestClient(app) as client:
        r = client.post("/api/accounts/login", json={"phone": "9000000001", "otp": "1234"})
        assert r.status_code == 200
        headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

        invs = client.get("/api/billing/invoices", headers=headers)
        assert invs.status_code == 200
        assert len(invs.json()) > 0

        summary = client.get("/api/dashboard/summary", headers=headers)
        assert summary.status_code == 200
        assert summary.json()["kpis"]["total_billed"] > 0

        audit = client.get("/api/dashboard/audit", headers=headers)
        assert audit.status_code == 200
        assert len(audit.json()) > 0
