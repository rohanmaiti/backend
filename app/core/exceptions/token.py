from fastapi.exceptions import HTTPException
from fastapi import status

could_not_validate_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"})