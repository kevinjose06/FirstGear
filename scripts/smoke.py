import importlib
import pkgutil
import sys
from pathlib import Path
import httpx

BASE = "http://127.0.0.1:8000"

def main():
    with httpx.Client(base_url=BASE, timeout=10.0) as client:
        h = client.get("/api/health")
        assert h.status_code == 200, f"Health check failed: {h.text}"

        scripts_dir = Path(__file__).resolve().parent
        sys.path.insert(0, str(scripts_dir))
        mods = sorted(m.name for m in pkgutil.iter_modules([str(scripts_dir)]) if m.name.startswith("smoke_"))
        for name in mods:
            mod = importlib.import_module(name)
            if hasattr(mod, "run"):
                print(f"Running {name}...")
                mod.run(client)
        print("All smoke checks passed!")

if __name__ == "__main__":
    main()
