from datetime import datetime, timedelta, timezone
import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db
from .models import User

oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

def hash_pw(pw: str) -> str: return bcrypt.hashpw(pw.encode()[:72], bcrypt.gensalt()).decode()
def check_pw(pw: str, h: str) -> bool: return bcrypt.checkpw(pw.encode()[:72], h.encode())

def make_token(user_id: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=settings.token_minutes)
    return jwt.encode({"sub": str(user_id), "exp": exp}, settings.secret_key, algorithm="HS256")

def current_user(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> User:
    try:
        uid = int(jwt.decode(token, settings.secret_key, algorithms=["HS256"])["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(401, "Session expired. Sign in again.")
    user = db.get(User, uid)
    if not user: raise HTTPException(401, "Account not found.")
    return user
