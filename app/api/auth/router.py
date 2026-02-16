from fastapi import APIRouter, Request
from app.api.auth.request.request import LoginModel, SignupModel

router = APIRouter()

@router.post("/login")
async def login(data: LoginModel):
    return {
        "data": "data"
    }


router.post("/signup")
async def signup(data: SignupModel):
    
    return {
        "data": data
    }

