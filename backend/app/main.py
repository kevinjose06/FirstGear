import importlib
import pkgutil
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.core.db import Base, engine
from app.core.config import UPLOAD_DIR
from app.core.scheduler import scheduler
from app import modules

for m in pkgutil.iter_modules(modules.__path__):
    importlib.import_module(f"app.modules.{m.name}")

@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(engine)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    if not scheduler.running:
        scheduler.start()
    yield
    if scheduler.running:
        scheduler.shutdown(wait=False)

app = FastAPI(title="GearUp", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

for m in pkgutil.iter_modules(modules.__path__):
    mod = importlib.import_module(f"app.modules.{m.name}")
    if hasattr(mod, "router"):
        app.include_router(mod.router, prefix=f"/api/{m.name}", tags=[m.name])

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR), check_dir=False), name="uploads")

@app.get("/api/health")
def health():
    return {"status": "ok"}
