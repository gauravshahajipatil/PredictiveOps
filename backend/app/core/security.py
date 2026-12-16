from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db.session import get_db
from app.models.entities import User
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
def hash_password(password): return pwd.hash(password)
def verify_password(password, hashed): return pwd.verify(password, hashed)
def token_for(user):
    exp=datetime.now(timezone.utc)+timedelta(minutes=settings.access_token_minutes)
    return jwt.encode({"sub":str(user.id),"role":user.role,"exp":exp},settings.secret_key,algorithm="HS256")
def current_user(token:str=Depends(oauth), db:Session=Depends(get_db)):
    try: uid=int(jwt.decode(token,settings.secret_key,algorithms=["HS256"]).get("sub"))
    except (JWTError,TypeError,ValueError): raise HTTPException(status_code=401,detail="Invalid or expired token")
    user=db.get(User,uid)
    if not user: raise HTTPException(status_code=401,detail="User not found")
    return user
def require_admin(user=Depends(current_user)):
    if user.role!="admin": raise HTTPException(status_code=403,detail="Administrator access required")
    return user
