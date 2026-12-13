from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Iterable, Tuple

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    base = Path(filename or "upload").name
    cleaned = SAFE_NAME_RE.sub("_", base).strip("._")
    return cleaned or "document"


async def save_validated_upload(
    file: UploadFile,
    subdir: str,
    allowed_extensions: Iterable[str],
    max_mb: int | None = None,
) -> Tuple[str, str, int]:
    """Validate extension and size, store file safely under upload_root/subdir, and return (relative_path, clean_name, size_bytes)."""
    allowed = {ext.lower().lstrip(".") for ext in allowed_extensions}
    original_name = file.filename or "file"
    ext = Path(original_name).suffix.lower().lstrip(".")
    if ext not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '.{ext}'. Allowed types: {', '.join(sorted(allowed))}.",
        )

    limit_bytes = (max_mb or settings.MAX_UPLOAD_MB) * 1024 * 1024
    content = await file.read()
    size = len(content)
    if size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if size > limit_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {max_mb or settings.MAX_UPLOAD_MB} MB.",
        )

    clean_name = sanitize_filename(original_name)
    unique_name = f"{uuid.uuid4().hex}_{clean_name}"
    target_dir = settings.upload_root / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = (target_dir / unique_name).resolve()

    # Ensure path traversal cannot escape upload_root
    if settings.upload_root.resolve() not in target_path.parents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid upload path.")

    target_path.write_bytes(content)
    rel_path = target_path.relative_to(settings.upload_root.resolve()).as_posix()
    return rel_path, clean_name, size


def resolve_upload_path(relative_path: str) -> Path:
    root = settings.upload_root.resolve()
    candidate = (root / relative_path).resolve()
    if root not in candidate.parents or not candidate.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found.")
    return candidate
