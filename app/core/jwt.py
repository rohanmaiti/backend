from datetime import datetime, timedelta
from jose import jwt 
import uuid

from app.core.config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES

class JWTService:
    def create_access_token(user_id: str):
        to_encode = {
            "sub": str(user_id)
        }

        expire = datetime.utcnow() + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )

        jti = str(uuid.uuid4()) # unique token id  (json token id)

        to_encode.update({
            "exp": expire,
            "jti": jti
            })

        encoded_jwt = jwt.encode(
            to_encode,
            SECRET_KEY,
            algorithm=ALGORITHM
        )  

        return encoded_jwt
    
    def create_refresh_token(user_id: str):
        REFRESH_TOKEN_EXPIRE_DAYS = 7
        to_encode = {
            "sub": user_id,
        }

        expire = datetime.utcnow() + timedelta(
            days=REFRESH_TOKEN_EXPIRE_DAYS
        )

        jti = str(uuid.uuid4())

        to_encode.update({
            "exp": expire,
            "jti": jti,
            "type": "refresh"
        })

        return jwt.encode(
            to_encode,
            SECRET_KEY,
            algorithm=ALGORITHM
        )









