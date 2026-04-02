import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routes.query import router as query_router

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Forensic Email Retrieval System",
    description="AI-powered natural language to email forensic retrieval pipeline",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(query_router, tags=["Email Retrieval"])


@app.get("/health")
async def health():
    return {"status": "ok"}


# Static files must be mounted last — catch-all route
app.mount("/", StaticFiles(directory="static", html=True), name="static")
