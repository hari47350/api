from fastapi import APIRouter, UploadFile, File, Depends
from datetime import datetime, timezone
import uuid
import hashlib
import os

from auth.auth_middleware import get_current_user
from storage.s3_client import s3_client
from storage.mongo_client import db

router = APIRouter()

S3_BUCKET = os.getenv("S3_BUCKET_NAME")

@router.post("/upload")
def upload_document(
    document_type: str,
    file: UploadFile = File(...),
    user=Depends(get_current_user)
):
    # ---- SHA256 ----
    file_bytes = file.file.read()
    sha256_hash = hashlib.sha256(file_bytes).hexdigest()
    file.file.seek(0)

    # ---- S3 KEY ----
    s3_key = f"documents/{document_type}/{uuid.uuid4()}_{file.filename}"

    # ---- UPLOAD ----
    s3_client.upload_fileobj(
        file.file,
        S3_BUCKET,
        s3_key,
        ExtraArgs={"ContentType": file.content_type}
    )

    file_url = f"https://{S3_BUCKET}.s3.amazonaws.com/{s3_key}"

    # ---- SAVE METADATA ----
    doc_data = {
        
        "uploaded_by": user["_id"],
        "email": user["email"],
        "document_type": document_type,
        "original_filename": file.filename,
        "s3_key": s3_key,
        "file_url": file_url,
        "content_type": file.content_type,
        "sha256": sha256_hash,
        "uploaded_at": datetime.now(timezone.utc),
        "status": "uploaded"
    }

    result = db.raw_documents.insert_one(doc_data)

    return {
        "message": "File uploaded successfully",
        "document_id": str(result.inserted_id),  # ✅ THIS IS DOC ID
        "file_url": file_url,
        "sha256": sha256_hash
    }
