from app.core.jwt import JWTService, JWTError
from fastapi import Request
from jose import jwt
from app.core.config import SECRET_KEY, ALGORITHM
from fastapi.exceptions import HTTPException
from datetime import datetime
from app.core.redis.redis import redis_client
from app.api.auth.request.request import LoginModel, SignupModel


class AuthServices:
    async def handle_signup(data: SignupModel):
        # check db instance 
        user = 
        return 



    async def handle_login(request: Request):
        # check wheather the user already in db 
        # await user_not_in_db()
        access_token = JWTService().create_access_token()
        refresh_token = JWTService.create_refresh_token()

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }
    
    # async def handle_logout():

    async def handle_refresh(refresh_token: str):
        try:
            payload = jwt.decode(
                refresh_token,
                SECRECT_KEY,
                algorithms=[ALGORITHM]
            )

            if payload.get("type") != "refresh":
                raise HTTPException(status_code=401)
            
            user_id = payload.get("sub")

        except JWTError:
            raise HTTPException(status_code=401)
        
        new_access = JWTService().create_access_token({"sub": user_id})
        new_refresh = JWTService().create_refresh_token({"sub": user_id})


        return {
        "access_token": new_access,
        "refresh_token": new_refresh
        }
    
    async def handle_logout(token: str):
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        jti = payload.get("jti")
        exp = payload.get("exp")

        ttl = exp - int(datetime.utcnow().timestamp())

        redis_client.setex(jti, ttl, "revoked")

        return {
            "message": "Logged out successfully"
        }

        






