import os
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

import database
import auth

# Logging
error_logger = logging.getLogger("server_errors")
error_logger.setLevel(logging.ERROR)
efh = RotatingFileHandler("error.log", maxBytes=5*1024*1024, backupCount=3, encoding="utf-8")
error_logger.addHandler(efh)

# App
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(docs_url="/docs", redoc_url=None)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

# Security headers middleware
@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

# Global error handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    error_logger.error(f"{datetime.now()} | {request.url} | {str(exc)}")
    return JSONResponse(status_code=500, content={"error": "Internal server error", "code": 500})

# Startup
@app.on_event("startup")
async def startup():
    await database.init_db()
    print("✅ Server ready at http://0.0.0.0:8000")
    print("📁 Mini App: http://0.0.0.0:8000/app")

# Models
class InitDataBody(BaseModel):
    init_data: str

# JWT dependency
def get_current_user(request: Request):
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    token = auth_header[7:]
    return auth.verify_jwt(token)

# Routes
@app.get("/health")
async def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}

@app.post("/auth/telegram")
@limiter.limit("10/minute")
async def auth_telegram(request: Request, body: InitDataBody):
    user_data = auth.verify_telegram_init_data(body.init_data)

    telegram_id = user_data.get("id")
    if not telegram_id:
        raise HTTPException(status_code=401, detail="No user id in initData")

    existing = await database.get_user(telegram_id)
    if not existing:
        await database.create_user({
            "telegram_id": telegram_id,
            "username": user_data.get("username"),
            "first_name": user_data.get("first_name"),
            "last_name": user_data.get("last_name"),
            "language_code": user_data.get("language_code"),
            "is_premium": user_data.get("is_premium", False),
        })

    await database.update_user_active(telegram_id)
    user = await database.get_user(telegram_id)

    token = auth.create_jwt({
        "telegram_id": telegram_id,
        "username": user.get("username"),
    })

    return {
        "token": token,
        "user": {
            "telegram_id": user["telegram_id"],
            "username": user["username"],
            "first_name": user["first_name"],
            "stars_balance": user["stars_balance"],
            "is_premium": user["is_premium"],
        }
    }

@app.get("/me")
@limiter.limit("60/minute")
async def me(request: Request, payload: dict = Depends(get_current_user)):
    user = await database.get_user(payload["telegram_id"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@app.get("/leaderboard")
@limiter.limit("60/minute")
async def leaderboard(request: Request):
    rows = await database.get_leaderboard()
    return [{"rank": i+1, **r} for i, r in enumerate(rows)]

# Mount frontend LAST
app.mount("/app", StaticFiles(directory="frontend", html=True), name="frontend")
