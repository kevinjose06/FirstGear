import uuid
from pathlib import Path
from fastapi import UploadFile
from app.core.config import UPLOAD_DIR

def save_upload(file: UploadFile, subdir: str) -> str:
    target_dir = UPLOAD_DIR / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(file.filename or "upload.bin").suffix or ".bin"
    name = f"{uuid.uuid4().hex}{ext}"
    dest = target_dir / name
    with dest.open("wb") as f:
        while chunk := file.file.read(1024 * 1024):
            f.write(chunk)
    return f"/uploads/{subdir}/{name}"

def save_bytes(data: bytes, subdir: str, ext: str = ".png") -> str:
    target_dir = UPLOAD_DIR / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    if not ext.startswith("."):
        ext = f".{ext}"
    name = f"{uuid.uuid4().hex}{ext}"
    dest = target_dir / name
    dest.write_bytes(data)
    return f"/uploads/{subdir}/{name}"
