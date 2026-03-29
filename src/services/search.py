from sqlalchemy.orm import Session
from src.models.media import MediaItem, Upload, Fingerprint
from src.services.fingerprinting import FingerprintService

class SearchService:
    def __init__(self, db: Session):
        self.db = db

    def find_near_duplicates(self, target_hash: str, threshold: int = 5):
        """Finds media items with a fingerprint close to the target hash."""
        # Simple implementation: fetch all and filter
        # For production, use pgvector bit distance or a specialized index
        all_fingerprints = self.db.query(Fingerprint).all()
        results = []
        
        for fp in all_fingerprints:
            distance = FingerprintService.compare_hashes(target_hash, fp.hash_value)
            if distance <= threshold:
                results.append({
                    "media_item_id": fp.media_item_id,
                    "distance": distance
                })
        
        # Sort by distance (best match first)
        results.sort(key=lambda x: x["distance"])
        return results

    def get_provenance_timeline(self, media_item_id: str):
        """Returns all uploads for a specific media item, sorted by date."""
        return self.db.query(Upload)\
            .filter(Upload.media_item_id == media_item_id)\
            .order_by(Upload.uploaded_at.asc())\
            .all()
