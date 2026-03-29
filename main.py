from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.api.router import api_router

app = FastAPI(title="Media Provenance and Repost Detection System")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://127.0.0.1:8080", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")

@app.get("/")
async def root():
    return {"message": "Media Provenance API is running"}

if __name__ == "__main__":
    import uvicorn
    print("\n🚀 Deepfake Detection API Starting...")
    print("📍 Access the API at: http://localhost:8000")
    print("📊 API Docs: http://localhost:8000/docs")
    print("⚙️  ReDoc: http://localhost:8000/redoc\n")
    uvicorn.run(app, host="127.0.0.1", port=8000)
