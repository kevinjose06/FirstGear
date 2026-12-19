import importlib
import logging
import pkgutil
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.core.db import Base, SessionLocal, engine
from app.core.config import UPLOAD_DIR
from app.core.scheduler import scheduler
from app import modules

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("firstgear")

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

def _persist_error(path: str, method: str, status_code: int, error_type: str, message: str):
    try:
        from app.modules.platform.service import record_error
        with SessionLocal() as db:
            record_error(
                db,
                path=path,
                method=method,
                status_code=status_code,
                error_type=error_type,
                message=message,
            )
    except Exception:
        log.exception("Failed to persist error log")

@app.exception_handler(HTTPException)
async def _http_err_logger(request: Request, exc: HTTPException):
    if exc.status_code >= 400 and request.url.path.startswith("/api/"):
        log.warning("HTTP %s on %s %s: %s", exc.status_code, request.method, request.url.path, exc.detail)
        _persist_error(request.url.path, request.method, exc.status_code, "HTTPException", str(exc.detail))
    safe_detail = "Something went wrong on our side. Please try again." if exc.status_code >= 500 else exc.detail
    return JSONResponse(status_code=exc.status_code, content={"detail": safe_detail})

@app.exception_handler(RequestValidationError)
async def _validation_err_logger(request: Request, exc: RequestValidationError):
    log.warning("Validation error on %s %s: %s", request.method, request.url.path, exc.errors())
    _persist_error(request.url.path, request.method, 422, "ValidationError", str(exc.errors()))
    return JSONResponse(status_code=422, content={"detail": "Please check your details and try again."})

@app.exception_handler(Exception)
async def _unhandled_err_logger(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    _persist_error(request.url.path, request.method, 500, type(exc).__name__, str(exc))
    return JSONResponse(status_code=500, content={"detail": "Something went wrong on our side. Please try again."})

@app.get("/api/health")
def health():
    return {"status": "ok"}
