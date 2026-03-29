from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from src.db.session import get_db
from src.services.search import SearchService
from src.services.provenance import ProvenanceService

router = APIRouter()

@router.get("/{media_id}")
async def get_provenance(media_id: str, db: Session = Depends(get_db)):
    search_service = SearchService(db)
    
    # 1. Get all uploads for this media item
    uploads = search_service.get_provenance_timeline(media_id)
    if not uploads:
        raise HTTPException(status_code=404, detail="Media item not found")

    # 2. Rank uploads and find earliest
    ranked_results = ProvenanceService.rank_uploads(uploads)
    
    # 3. Calculate confidence
    confidence = ProvenanceService.calculate_confidence(ranked_results)

    return {
        "media_id": media_id,
        "earliest_upload": ranked_results[0] if ranked_results else None,
        "confidence_score": confidence,
        "timeline": ranked_results,
        "evidence": f"Found {len(ranked_results)} related uploads across platforms."
    }
