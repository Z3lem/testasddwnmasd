import hmac
import hashlib
import os
from urllib.parse import unquote, parse_qsl
from jose import jwt, JWTError
from fastapi import HTTPException
from datetime import datetime, timedelta

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
JWT_SECRET = os.getenv("JWT_SECRET", "secret")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))

def verify_telegram_init_data(init_data: str) -> dict:
    try:
        parsed = dict(parse_qsl(unquote(init_data), keep_blank_values=True))
        hash_value = parsed.pop("hash", None)
        if not hash_value:
            raise HTTPException(status_code=401, detail="Missing hash")

        data_check_string = "\n".join(
            f"{k}={v}" for k, v in sorted(parsed.items())
        )

        secret_key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        computed_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

        if not hmac.compare_digest(computed_hash, hash_value):
            raise HTTPException(status_code=401, detail="Invalid initData")

        import json
        user_str = parsed.get("user", "{}")
        user = json.loads(user_str)
        return user
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"initData error: {str(e)}")

def create_jwt(payload: dict) -> str:
    data = payload.copy()
    data["exp"] = datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MINUTES)
    return jwt.encode(data, JWT_SECRET, algorithm="HS256")

def verify_jwt(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
