import notion_routes
from fastapi import FastAPI, APIRouter, HTTPException, Response, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
import uuid
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timezone

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI()
api_router = APIRouter(prefix="/api")

# ── Models ──

class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

class StatusCheck(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

# ── Health & Basic Routes ──

@api_router.get("/health")
async def healthcheck():
    return {"status": "ok"}

@api_router.get("/")
async def root():
    return {"message": "Hello World"}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    return StatusCheck(client_name=input.client_name)

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    return []

# ── Temporary placeholders (Database disabled) ──

@api_router.post("/auth/register")
async def register(req: RegisterRequest):
    raise HTTPException(status_code=503, detail="Database temporarily disabled")

@api_router.post("/auth/login")
async def login(req: LoginRequest):
    raise HTTPException(status_code=503, detail="Database temporarily disabled")

@api_router.get("/auth/me")
async def get_me():
    raise HTTPException(status_code=401, detail="Not authenticated")

@api_router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie(key="session_token", path="/", samesite="none", secure=True)
    return {"message": "Logged out"}

@api_router.get("/favorites")
async def get_favorites():
    return []

app.include_router(api_router)
app.include_router(notion_routes.router, prefix="/api")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Serve React frontend static files ──

static_root = ROOT_DIR / "static"
if (static_root / "static").is_dir():
    app.mount("/static", StaticFiles(directory=str(static_root / "static")), name="static_assets")
if (static_root / "videos").is_dir():
    app.mount("/videos", StaticFiles(directory=str(static_root / "videos")), name="videos")

@app.get("/{full_path:path}", include_in_schema=False)
async def serve_react(full_path: str, request: Request):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404)
    file_path = static_root / full_path
    if file_path.exists() and file_path.is_file():
        return FileResponse(str(file_path))
    index_file = static_root / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"status": "ok"}
