from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, EmailStr
from app.services.auth_service import AuthService
from app.core.security import create_access_token, create_refresh_token, verify_token
from app.core.auth_middleware import get_current_user
from app.models.user import UserCreate, User, TokenData, UserRole

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    user: User


class RegisterRequest(UserCreate):
    pass


class TokenRefreshRequest(BaseModel):
    refresh_token: str


class TokenRefreshResponse(BaseModel):
    access_token: str


class APIKeyCreateRequest(BaseModel):
    name: str
    expires_in_days: int = None


class APIKeyCreateResponse(BaseModel):
    api_key: str
    message: str = "Save this key securely. It won't be shown again."


@router.post("/register", response_model=LoginResponse, status_code=status.HTTP_201_CREATED)
async def register(request: RegisterRequest):
    """Register a new user"""
    auth_service = AuthService()
    
    try:
        user = await auth_service.register_user(request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    access_token = create_access_token(str(user.id), user.email, user.role)
    refresh_token = create_refresh_token(str(user.id))
    
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=user
    )


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Login with email and password"""
    auth_service = AuthService()
    user = await auth_service.authenticate_user(request.email, request.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    access_token = create_access_token(str(user.id), user.email, user.role)
    refresh_token = create_refresh_token(str(user.id))
    
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=user
    )


@router.post("/refresh", response_model=TokenRefreshResponse)
async def refresh_token(request: TokenRefreshRequest):
    """Refresh access token using refresh token"""
    token_data = verify_token(request.refresh_token)
    
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    auth_service = AuthService()
    user = await auth_service.get_user_by_id(token_data.user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    access_token = create_access_token(str(user.id), user.email, user.role)
    return TokenRefreshResponse(access_token=access_token)


@router.post("/logout")
async def logout(current_user: TokenData = Depends(get_current_user)):
    """Logout user by blacklisting token"""
    auth_service = AuthService()
    await auth_service.add_token_to_blacklist("", current_user.exp)
    return {"message": "Logged out successfully"}


@router.post("/api-key", response_model=APIKeyCreateResponse)
async def create_api_key(
    request: APIKeyCreateRequest,
    current_user: TokenData = Depends(get_current_user)
):
    """Create API key for current user"""
    auth_service = AuthService()
    api_key = await auth_service.create_api_key(
        current_user.user_id,
        request.name,
        request.expires_in_days
    )
    
    return APIKeyCreateResponse(api_key=api_key)


@router.get("/me", response_model=User)
async def get_current_user_info(current_user: TokenData = Depends(get_current_user)):
    """Get current user information"""
    auth_service = AuthService()
    user = await auth_service.get_user_by_id(current_user.user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user
