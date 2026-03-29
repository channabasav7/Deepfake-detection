from sqlalchemy import Column, String, DateTime, ForeignKey, Float, JSON
from sqlalchemy.orm import relationship
from src.db.session import Base
import datetime
import uuid

class MediaItem(Base):
    __tablename__ = "media_items"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    type = Column(String)  # 'image' or 'video'
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    uploads = relationship("Upload", back_populates="media_item")
    fingerprints = relationship("Fingerprint", back_populates="media_item")

class Upload(Base):
    __tablename__ = "uploads"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    media_item_id = Column(String, ForeignKey("media_items.id"))
    platform = Column(String)
    source_url = Column(String)
    uploaded_at = Column(DateTime)
    metadata_json = Column(JSON)  # quality, resolution, etc.
    confidence_score = Column(Float)

    media_item = relationship("MediaItem", back_populates="uploads")

class Fingerprint(Base):
    __tablename__ = "fingerprints"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    media_item_id = Column(String, ForeignKey("media_items.id"))
    hash_value = Column(String)  # The perceptual hash
    frame_index = Column(Float, nullable=True)  # For video frames

    media_item = relationship("MediaItem", back_populates="fingerprints")
