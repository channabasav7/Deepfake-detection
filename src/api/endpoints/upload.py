from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from src.db.session import get_db
from src.services.fingerprinting import FingerprintService
from src.models.media import MediaItem, Upload, Fingerprint
import datetime
import shutil
import os

router = APIRouter()

@router.post("/")
async def upload_media(
    platform: str,
    source_url: str,
    uploaded_at: datetime.datetime,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    content = await file.read()
    
    # 1. Generate Fingerprint
    if file.content_type.startswith("image"):
        media_type = "image"
        hash_val = FingerprintService.generate_image_hash(content)
        hashes = [hash_val]
    elif file.content_type.startswith("video"):
        media_type = "video"
        # For video, we save to temp file because cv2 needs a path
        temp_path = f"temp_{file.filename}"
        with open(temp_path, "wb") as buffer:
            buffer.write(content)
        hashes = FingerprintService.generate_video_fingerprint(temp_path)
        os.remove(temp_path)
    else:
        raise HTTPException(status_code=400, detail="Unsupported media type")

    # 2. Check for existing media item (near-duplicate)
    # For simplicity, we just check if the first hash matches exactly for now
    # In search_service, we'll have a more robust near-duplicate check
    existing_fp = db.query(Fingerprint).filter(Fingerprint.hash_value == hashes[0]).first()
    
    if existing_fp:
        media_item_id = existing_fp.media_item_id
    else:
        # Create new MediaItem
        new_media = MediaItem(type=media_type)
        db.add(new_media)
        db.commit()
        db.refresh(new_media)
        media_item_id = new_media.id
        
        # Save Fingerprints
        for h in hashes:
            fp = Fingerprint(media_item_id=media_item_id, hash_value=h)
            db.add(fp)

    # 3. Create Upload record
    new_upload = Upload(
        media_item_id=media_item_id,
        platform=platform,
        source_url=source_url,
        uploaded_at=uploaded_at,
        metadata_json={"filename": file.filename, "content_type": file.content_type}
    )
    db.add(new_upload)
    db.commit()

    return {"media_item_id": media_item_id, "status": "success"}
