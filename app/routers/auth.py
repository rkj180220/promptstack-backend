from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
import jwt
from pydantic import BaseModel, EmailStr

from ..config import settings
from ..prisma_client import prisma
from .. import schemas

router = APIRouter(prefix="/auth", tags=["authentication"])

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = "your-secret-key-change-in-production"  # In production, use environment variable
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

security = HTTPBearer()

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: schemas.UserMe

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user_from_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = await prisma.users.find_unique(where={"email": email})
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

@router.post("/login", response_model=LoginResponse)
async def login(login_data: LoginRequest):
    # Find user by email
    user = await prisma.users.find_unique(where={"email": login_data.email})
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify password
    if not verify_password(login_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    
    # Get user memberships for response
    memberships = await prisma.team_memberships.find_many(
        where={"user_id": user.id}, 
        include={"team": True}
    )
    teams = [schemas.Team(id=m.team.id, name=m.team.name) for m in memberships if m.team]
    
    user_response = schemas.UserMe(
        id=user.id,
        email=user.email,
        name=user.name,
        created_at=user.created_at,
        teams=teams,
        domains=[],
    )
    
    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        user=user_response
    )

@router.post("/register", response_model=LoginResponse)
async def register(register_data: RegisterRequest):
    # Check if user already exists
    existing_user = await prisma.users.find_unique(where={"email": register_data.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Hash password
    hashed_password = get_password_hash(register_data.password)
    
    # Create user
    user = await prisma.users.create(data={
        "email": register_data.email,
        "name": register_data.name,
        "password_hash": hashed_password,
    })
    
    # Add to General team
    general_team = await prisma.teams.find_unique(where={"name": "General"})
    if general_team:
        await prisma.team_memberships.create(data={
            "user_id": user.id,
            "team_id": general_team.id,
            "role": "member"
        })
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    
    # Get user memberships for response
    memberships = await prisma.team_memberships.find_many(
        where={"user_id": user.id}, 
        include={"team": True}
    )
    teams = [schemas.Team(id=m.team.id, name=m.team.name) for m in memberships if m.team]
    
    user_response = schemas.UserMe(
        id=user.id,
        email=user.email,
        name=user.name,
        created_at=user.created_at,
        teams=teams,
        domains=[],
    )
    
    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        user=user_response
    )

@router.get("/me", response_model=schemas.UserMe)
async def get_current_user(current_user = Depends(get_current_user_from_token)):
    memberships = await prisma.team_memberships.find_many(
        where={"user_id": current_user.id}, 
        include={"team": True}
    )
    teams = [schemas.Team(id=m.team.id, name=m.team.name) for m in memberships if m.team]
    
    return schemas.UserMe(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        created_at=current_user.created_at,
        teams=teams,
        domains=[],
    )

@router.post("/logout")
async def logout():
    # In a real application, you might want to blacklist the token
    # For now, we'll just return a success message
    return {"message": "Successfully logged out"}
