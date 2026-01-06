from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId
from auth.auth_middleware import get_current_user
from storage.mongo_client import db
from storage.s3_client import s3_client
import os

router = APIRouter()

S3_BUCKET = os.getenv("S3_BUCKET_NAME")

@router.get("/download/{document_id}")
def download_document(
    document_id: str,
    user=Depends(get_current_user)
):
    # 1️⃣ Fetch document
    doc = db.raw_documents.find_one({
        "_id": ObjectId(document_id),
        "uploaded_by": user["_id"]   # 🔐 AUTHORIZATION
    })

    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # 2️⃣ Generate SIGNED URL (24 HOURS)
    signed_url = s3_client.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": S3_BUCKET,
            "Key": doc["s3_key"]
        },
        ExpiresIn=86400   # ✅ 24 HOURS
    )

    return {
        "document_id": document_id,
        "download_url": signed_url
    }
