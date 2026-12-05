from fastapi import APIRouter, File, HTTPException, UploadFile
from ..database import get_db, log_event, new_id, now
from ..schemas import TextIn
from ..services.document_service import extract_pdf_text
from ..utils.validation import validate_text, validate_upload

router = APIRouter(prefix="/api/documents", tags=["documents"])


def doc_row(r) -> dict:
    return {
        "id": r["id"],
        "filename": r["filename"],
        "document_type": r["document_type"],
        "created_at": r["created_at"],
        "char_count": len(r["extracted_text"] or ""),
        "preview": (r["extracted_text"] or "")[:220],
    }


def _insert(filename: str, text: str, kind: str) -> dict:
    did = new_id("doc")
    with get_db() as db:
        db.execute(
            "INSERT INTO documents (id,filename,document_type,extracted_text,created_at) VALUES (?,?,?,?,?)",
            (did, filename, kind, text, now()),
        )
        r = db.execute("SELECT * FROM documents WHERE id=?", (did,)).fetchone()
    log_event("notes_uploaded", f"Added study notes '{filename}' ({len(text)} chars)")
    return doc_row(r)


@router.post("/upload", status_code=201)
async def upload(file: UploadFile = File(...)):
    data = await file.read()
    try:
        validate_upload(file.filename or "", file.content_type or "", data)
        text = extract_pdf_text(data)
    except HTTPException as e:
        log_event("error", f"Upload '{file.filename}' rejected: {e.detail}")
        raise
    return _insert(file.filename, text, "pdf")


@router.post("/text", status_code=201)
def add_text(body: TextIn):
    try:
        text = validate_text(body.text)
    except HTTPException as e:
        log_event("error", f"Notes rejected: {e.detail}")
        raise
    kind = "notes" if body.kind == "text" else body.kind
    name = (body.title or "").strip() or "Pasted study notes"
    return _insert(name, text, kind)


@router.get("")
def list_documents():
    with get_db() as db:
        rows = db.execute("SELECT * FROM documents ORDER BY created_at DESC, rowid DESC").fetchall()
    return [doc_row(r) for r in rows]


@router.delete("/{doc_id}", status_code=204)
def delete_document(doc_id: str):
    with get_db() as db:
        r = db.execute("SELECT filename FROM documents WHERE id=?", (doc_id,)).fetchone()
        if not r:
            raise HTTPException(404, "Study notes not found.")
        db.execute("DELETE FROM documents WHERE id=?", (doc_id,))
    log_event("notes_removed", f"Removed study notes '{r['filename']}'")
