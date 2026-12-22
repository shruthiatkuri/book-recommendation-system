from fastapi import APIRouter, Form, Depends, HTTPException, status
from app.security.authorization import hash_password, verify_password, create_access_token, get_current_user
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User


router= APIRouter()


@router.post("/register", description="Register a new account by providing your full name, email address (username), and password.")
def register(full_name: str= Form(...),
             form_data:OAuth2PasswordRequestForm= Depends(),
             db: Session=Depends(get_db)):
    """Register a new user account.

    Args:
        full_name: The full name of the user submitted through the form.
        form_data: The submitted username (used as the email address)
            and password.
        db: The database session used to check and create the user.

    Returns:
        dict: A success message and the registered user's email and
        full name.

    Raises:
        HTTPException: If a user with the submitted email already exists,
            with status code 409 (Conflict).
    """
    
    user= db.query(User).filter(User.email == form_data.username).first()
    if user is not None:
        raise HTTPException(status_code= 409,
                            detail= "User already exists")

    register= hash_password(form_data.password)
    new_user= User(email= form_data.username,
                   full_name= full_name,
                   password_hash= register)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User registered sucessfully",
        "email": new_user.email,
        "full_name": new_user.full_name
    }



@router.post("/token", description= "Log in using your email address and password.")
def login(form: OAuth2PasswordRequestForm = Depends(),
          db: Session=Depends(get_db)):
    
    """Authenticate a user and generate a JWT access token.

    Args:
        form: The submitted login credentials, where username contains
            the user's email address and password contains the plain-text
            password.
        db: The database session used to retrieve the user.

    Returns:
        dict: A dictionary containing the JWT access token and its
        token type ("bearer").

    Raises:
        HTTPException: If the email address is not found or the password
            is incorrect, with status code 401 (Unauthorized).
    """
    
    user= db.query(User).filter(User.email == form.username).first()

    if user is None or not verify_password(form.password, user.password_hash):
        raise HTTPException(status_code= status.HTTP_401_UNAUTHORIZED,
                            detail=" Incorrect email or password")
    
    token= create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer"
    }


@router.get("/me")
def read_me(current_user: User= Depends(get_current_user)):

    """Retrieve the profile information of the authenticated user.

    Args:
        current_user: The authenticated user obtained from the access token.

    Returns:
        dict: A dictionary containing the user's ID, email address,
        and role.
    """
    
    return {
        "id": current_user.id,
        "email": current_user.email,
        "role": current_user.role
    }