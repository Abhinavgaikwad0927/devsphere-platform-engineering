
from fastapi import FastAPI

from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    jobs,
    dashboard,
    jenkins,
    approvals,
)


app = FastAPI(
    title="DevSphere API",
    description="Self-Service Developer Platform",
    version="1.0.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(jobs.router)

app.include_router(dashboard.router)

app.include_router(jenkins.router)

app.include_router(approvals.router)


@app.get("/")
def home():

    return {
        "message": "Welcome to DevSphere Platform API"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "DevSphere Backend",
    }

