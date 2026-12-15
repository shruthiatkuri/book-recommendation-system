
import os
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from app.database import get_db
from app.models import User


SECRET_KEY= os.getenv("SECRET_KEY")
ALGORITHM ="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context= CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme= OAuth2PasswordBearer(tokenUrl= "token")


def hash_password(plain: str) -> str:
    """Hash a plain-text password.

    Args:
        plain: The plain-text password to hash.

    Returns:
        The hashed password string.
    """

    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> str:
    """Verify a password against its stored hash.

    Args:
        plain: The plain-text password to verify.
        hashed: The stored hashed password.

    Returns:
        True if the password matches the hash, otherwise False.
    """

    return pwd_context.verify(plain, hashed)


def create_access_token(user_id: int) -> str:
    """Create a JWT access token for a user.

    Args:
        user_id: The ID of the user who will own the token.

    Returns:
        A signed JWT containing the user ID and expiration time.
    """

    expire= datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload= {
        "sub": str(user_id),
        "exp": expire,
        "type": "access"
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> int | None:
    """Decode a JWT access token and retrieve its user ID.

    Args:
        token: The JWT access token to decode and validate.

    Returns:
        The user ID if the token is valid and contains a valid user ID;
        otherwise, None.
    """

    try:
        payload= jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return int(payload["sub"])

    except (JWTError, KeyError, ValueError):
        return None


def get_current_user(
        token: str= Depends(oauth2_scheme),
        db:Session=Depends(get_db)) -> User:
    """Retrieve the authenticated user from the access token.

    Args:
        token: The JWT access token extracted from the request.
        db: The database session used to retrieve the user.

    Returns:
        The User object associated with the token.

    Raises:
        HTTPException: If the token is invalid or expired, or if the
            user associated with the token no longer exists.
    """

    user_id= decode_access_token(token)

    if user_id is None:
        raise HTTPException(status_code= 401,
                            detail=" Invlid or expired token"

        )
    user= db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code= 401,
                            detail= "User no longer exists")
    return user



def require_admin(current_user: User= Depends(get_current_user))-> User:
    """Verify that the current user has administrator privileges.

    Args:
        current_user: The authenticated user retrieved from the access token.

    Returns:
        The current user if they have the admin role.

    Raises:
        HTTPException: If the current user does not have administrator
            privileges, with status code 403 (Forbidden).
    """
    
    if current_user.role != "admin":
        raise HTTPException(status_code= 403,
                            detail= "Admin access required")
    return current_user


