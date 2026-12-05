import json
from fastapi import APIRouter, File, HTTPException, UploadFile
from ..database import get_db, new_id, now, log_event
from ..schemas import TextIn
from ..services.document_service import extract_pdf_text
from ..utils.validation import validate_text, validate_upload

router = APIRouter(prefix="/api/documents", tags=["documents"])


def doc_row(r) -> dict:
    return {
        "id": r["id"], "filename": r["filename"], "document_type": r["document_type"], "summary": r["summary"],
        "created_at": r["created_at"], "analyzed": r["analysis_source"] is not None,
        "analysis_source": r["analysis_source"], "analysis_note": r["analysis_note"],
        "char_count": len(r["extracted_text"] or ""),
        "analysis": json.loads(r["analysis_json"]) if r["analysis_json"] else None,
    }


def _insert(filename: str, text: str, kind: str) -> dict:
    did = new_id("doc")
    with get_db() as db:
        db.execute("INSERT INTO documents (id,filename,document_type,extracted_text,created_at) VALUES (?,?,?,?,?)",
                   (did, filename, kind, text, now()))
        r = db.execute("SELECT * FROM documents WHERE id=?", (did,)).fetchone()
    log_event("document_uploaded", f"Added '{filename}' ({len(text)} chars)")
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
        log_event("error", f"Text rejected: {e.detail}")
        raise
    kind = "email" if body.kind == "email" else "text"
    name = (body.title or "").strip() or ("Pasted email" if kind == "email" else "Pasted text")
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
            raise HTTPException(404, "Document not found.")
        db.execute("DELETE FROM tasks WHERE document_id=?", (doc_id,))
        db.execute("DELETE FROM documents WHERE id=?", (doc_id,))
    log_event("document_removed", f"Removed '{r['filename']}' and its tasks")
