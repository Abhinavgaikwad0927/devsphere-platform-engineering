from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="DevSphere API",
    description="Self-Service Developer Platform",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"message": "Welcome to DevSphere Platform API"}

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "DevSphere Backend"
    }

@app.get("/api/dashboard")
def dashboard():
    return {
        "total_executions": 0,
        "successful_jobs": 0,
        "running_jobs": 0,
        "failed_jobs": 0
    }
