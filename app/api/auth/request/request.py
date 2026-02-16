from pydantic import BaseModel
from typing import Optional


class LoginModel(BaseModel):
    email: str
    password: str



class SignupModel(LoginModel):
    first_name: Optional[str]
    last_name: Optional[str]

