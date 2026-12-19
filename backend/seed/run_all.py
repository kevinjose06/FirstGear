import importlib
import inspect
import pkgutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.db import Base, SessionLocal, engine
import app.main  # noqa: F401 - imports all modules so tables are registered
import seed as seed_pkg

def main():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        modules = sorted(m.name for m in pkgutil.iter_modules(seed_pkg.__path__) if m.name.startswith("seed_"))
        for name in modules:
            mod = importlib.import_module(f"seed.{name}")
            if hasattr(mod, "run"):
                print(f"Running {name}...")
                if len(inspect.signature(mod.run).parameters) == 0:
                    db.commit()
                    mod.run()
                else:
                    mod.run(db)
                    db.commit()
        db.commit()
        print("Seed completed successfully.")
    finally:
        db.close()

if __name__ == "__main__":
    main()
