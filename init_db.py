from src.db.session import engine, Base
from src.models.media import MediaItem, Upload, Fingerprint

def init_db():
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully.")

if __name__ == "__main__":
    init_db()
