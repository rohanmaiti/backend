from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.core.config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS
from app.utils.redis import redis_client
from app.utils.common import generate_secure_token
import uuid


# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def create_refresh_token(user_id: uuid.UUID) -> str:
    """Create refresh token"""
    token_data = {
        "user_id": str(user_id),
        "type": "refresh",
        "exp": datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
        "jti": generate_secure_token(16)  # unique token id
    }
    
    return jwt.encode(token_data, SECRET_KEY, algorithm=ALGORITHM)


async def store_refresh_token(user_id: uuid.UUID, token: str) -> bool:
    """Store refresh token in Redis"""
    key = f"refresh:{user_id}"
    ttl = REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60  # Convert to seconds
    return await redis_client.set(key, token, ttl)


async def verify_refresh_token(token: str) -> Optional[uuid.UUID]:
    """Verify and return user_id from refresh token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("user_id")
        token_type: str = payload.get("type")
        
        if not user_id or token_type != "refresh":
            return None
        
        # Check if token exists in Redis
        stored_token = await redis_client.get(f"refresh:{user_id}")
        if stored_token != token:
            return None
        
        return uuid.UUID(user_id)
    except (JWTError, ValueError):
        return None


async def revoke_refresh_token(user_id: uuid.UUID) -> bool:
    """Remove refresh token from Redis"""
    key = f"refresh:{user_id}"
    return await redis_client.delete(key)


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate access token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        token_type: str = payload.get("type")
        
        if token_type != "access":
            return None
        
        return payload
    except JWTError:
        return None


async def blacklist_token(token: str) -> bool:
    """Add token to blacklist"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        exp = payload.get("exp")
        jti = payload.get("jti", token[-16:])  # Use last 16 chars as fallback
        
        if exp:
            # Calculate TTL based on token expiry
            ttl = exp - datetime.utcnow().timestamp()
            if ttl > 0:
                return await redis_client.set(f"blacklist:{jti}", True, int(ttl))
        
        return False
    except JWTError:
        return False


async def is_token_blacklisted(token: str) -> bool:
    """Check if token is blacklisted"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM], options={"verify_exp": False})
        jti = payload.get("jti", token[-16:])
        return await redis_client.exists(f"blacklist:{jti}")
    except JWTError:
        return True  # Consider invalid tokens as blacklisted


class SecurityService: 
    password_context = CryptContext(
        schemes=["bcrypt"],
        deprecate="auto"
    )
    
    def hash_password(self, password: str) -> str:
        return self.password_context.hash(password)
    
    def verify_password(self, password: str, hashed_password:str) -> bool:
        return self.password_context.verify(password, hashed_password)
