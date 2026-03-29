from src.models.media import Upload
from typing import List, Dict

class ProvenanceService:
    @staticmethod
    def rank_uploads(uploads: List[Upload]) -> List[Dict]:
        """
        Ranks uploads to find the earliest/most original source.
        Signals: Timestamp (weight: 0.7), Resolution (weight: 0.2), Bitrate/Quality (weight: 0.1).
        """
        if not uploads:
            return []

        ranked_results = []
        for upload in uploads:
            # Basic score based on age (earlier is better)
            # In a real system, we'd normalize these values
            timestamp_score = 1.0 / (upload.uploaded_at.timestamp() + 1e-6)
            
            # Quality signals from metadata
            quality_score = upload.metadata_json.get("quality_score", 0.5)
            resolution_score = upload.metadata_json.get("resolution_score", 0.5)
            
            # Weighted average
            total_score = (timestamp_score * 0.7) + (quality_score * 0.1) + (resolution_score * 0.2)
            
            ranked_results.append({
                "upload_id": upload.id,
                "platform": upload.platform,
                "source_url": upload.source_url,
                "uploaded_at": upload.uploaded_at,
                "score": total_score
            })

        # Sort by score descending (highest score is most likely original)
        ranked_results.sort(key=lambda x: x["score"], reverse=True)
        return ranked_results

    @staticmethod
    def calculate_confidence(ranked_results: List[Dict]) -> float:
        """Calculates a confidence score for the top result."""
        if not ranked_results:
            return 0.0
        
        if len(ranked_results) == 1:
            return 0.8  # Default confidence for single source
        
        # If the top result is significantly earlier than the second, high confidence
        score_diff = ranked_results[0]["score"] - ranked_results[1]["score"]
        confidence = min(0.95, 0.7 + score_diff * 10)
        
        return confidence
