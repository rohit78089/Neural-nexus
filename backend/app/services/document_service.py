import fitz  # PyMuPDF
from fastapi import HTTPException


class ScannedPdfError(Exception):
    pass


def extract_pdf_text(data: bytes) -> str:
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception:
        raise HTTPException(status_code=422, detail="Could not read this PDF. It may be corrupted or password-protected.")
    if doc.needs_pass:
        raise HTTPException(status_code=422, detail="This PDF is password-protected.")
    text = "\n".join(page.get_text() for page in doc).strip()
    pages = len(doc)
    doc.close()
    if len(text) < 20:
        raise HTTPException(
            status_code=422,
            detail=f"No selectable text found in this {pages}-page PDF. It looks scanned. OCR is not supported in this MVP, so please paste the text instead.",
        )
    return text
