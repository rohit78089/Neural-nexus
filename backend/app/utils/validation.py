from fastapi import HTTPException
from .. import config


def validate_upload(filename: str, content_type: str, data: bytes) -> None:
    if not filename or not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=415, detail="Only PDF files are supported.")
    if content_type and content_type not in ("application/pdf", "application/octet-stream", "application/x-pdf"):
        raise HTTPException(status_code=415, detail="File type must be PDF.")
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="The file is empty.")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 10 MB).")
    if not data.startswith(b"%PDF"):
        raise HTTPException(status_code=415, detail="This does not look like a valid PDF.")


def validate_text(text: str) -> str:
    text = (text or "").strip()
    if len(text) < 10:
        raise HTTPException(status_code=400, detail="Text is too short to analyze.")
    if len(text) > config.MAX_TEXT_CHARS:
        raise HTTPException(status_code=413, detail=f"Text too long (max {config.MAX_TEXT_CHARS} characters).")
    return text
