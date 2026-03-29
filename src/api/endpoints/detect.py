from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.db.session import get_db
from src.services.downloader import MediaDownloader
from src.services.fingerprinting import FingerprintService
from src.services.search import SearchService
from src.services.provenance import ProvenanceService
from src.models.media import MediaItem, Upload, Fingerprint
from pydantic import BaseModel, HttpUrl
from typing import Optional
import datetime
import os

router = APIRouter()

class DetectRequest(BaseModel):
    url: HttpUrl
    platform: Optional[str] = "unknown"
    uploaded_at: Optional[datetime.datetime] = None

@router.post("/")
async def detect_repost(
    request: DetectRequest,
    db: Session = Depends(get_db)
):
    """
    Detects if media from a URL is a repost and finds the earliest known upload.
    
    Process:
    1. Download media from URL
    2. Generate fingerprints
    3. Search for near-duplicates
    4. Return provenance information
    """
    # 1. Download media from URL
    try:
        content, content_type, filename = await MediaDownloader.download_media(str(request.url))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to download media: {str(e)}")
    
    # 2. Generate fingerprints
    temp_path = None
    try:
        if content_type.startswith("image"):
            media_type = "image"
            hash_val = FingerprintService.generate_image_hash(content)
            hashes = [hash_val]
        elif content_type.startswith("video"):
            media_type = "video"
            # Save to temp file for video processing
            ext = os.path.splitext(filename)[1] or ".mp4"
            temp_path = MediaDownloader.save_to_temp_file(content, suffix=ext)
            hashes = FingerprintService.generate_video_fingerprint(temp_path)
        else:
            raise HTTPException(status_code=400, detail="Unsupported media type")
        
        if not hashes:
            raise HTTPException(status_code=400, detail="Failed to generate fingerprints")
        
        # 3. Search for near-duplicates
        search_service = SearchService(db)
        target_hash = hashes[0]  # Use first hash for search
        
        # Find near-duplicate media items
        near_duplicates = search_service.find_near_duplicates(target_hash, threshold=5)
        
        if not near_duplicates:
            # No matches found - this appears to be new content
            return {
                "is_repost": False,
                "message": "No similar media found in database. This appears to be original content.",
                "media_type": media_type,
                "source_url": str(request.url),
                "confidence_score": 0.0
            }
        
        # 4. Get provenance for the best matching media item
        best_match = near_duplicates[0]
        media_item_id = best_match["media_item_id"]
        similarity_distance = best_match["distance"]
        
        # Get all uploads for this media item
        uploads = search_service.get_provenance_timeline(media_item_id)
        
        if not uploads:
            return {
                "is_repost": True,
                "message": "Similar media found but no upload history available.",
                "media_item_id": media_item_id,
                "similarity_distance": similarity_distance,
                "confidence_score": 0.5
            }
        
        # 5. Rank uploads to find earliest
        ranked_results = ProvenanceService.rank_uploads(uploads)
        confidence = ProvenanceService.calculate_confidence(ranked_results)
        
        # Determine if the provided URL is likely a repost
        # If the earliest upload is different from the provided URL, it's a repost
        earliest_upload = ranked_results[0]
        is_repost = earliest_upload["source_url"] != str(request.url)
        
        # 6. Prepare response
        response = {
            "is_repost": is_repost,
            "media_type": media_type,
            "source_url": str(request.url),
            "similarity_distance": similarity_distance,
            "media_item_id": media_item_id,
            "earliest_known_upload": {
                "url": earliest_upload["source_url"],
                "platform": earliest_upload["platform"],
                "uploaded_at": earliest_upload["uploaded_at"].isoformat() if earliest_upload["uploaded_at"] else None,
                "score": earliest_upload["score"]
            },
            "confidence_score": confidence,
            "total_matches": len(uploads),
            "timeline": [
                {
                    "url": r["source_url"],
                    "platform": r["platform"],
                    "uploaded_at": r["uploaded_at"].isoformat() if r["uploaded_at"] else None,
                    "score": r["score"]
                }
                for r in ranked_results[:10]  # Limit to top 10
            ],
            "evidence": f"Found {len(uploads)} related upload(s) with similarity distance {similarity_distance}. "
                       f"Earliest upload detected on {earliest_upload['platform']}."
        }
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing media: {str(e)}")
    finally:
        # Clean up temp file if created
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except:
                pass

