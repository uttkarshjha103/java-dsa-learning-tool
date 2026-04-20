from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, APIKeyHeader
from app.core.security import verify_token
from app.services.auth_service import AuthService
from app.models.user import TokenData, UserRole

security = HTTPBearer()
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def get_current_user(credentials: HTTPAuthCredentials = Depends(security)) -> TokenData:
    """Verify JWT token and return token data"""
    token = credentials.credentials
    token_data = verify_token(token)
    
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Check if token is blacklisted
    auth_service = AuthService()
    if await auth_service.is_token_blacklisted(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return token_data


async def get_current_user_from_api_key(api_key: str = Depends(api_key_header)) -> str:
    """Verify API key and return user_id"""
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required"
        )
    
    auth_service = AuthService()
    user_id = await auth_service.verify_api_key(api_key)
    
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )
    
    return user_id


async def require_role(required_role: UserRole):
    """Factory for role-based access control"""
    async def check_role(current_user: TokenData = Depends(get_current_user)) -> TokenData:
        if current_user.role != required_role and current_user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This operation requires {required_role} role"
            )
        return current_user
    return check_role
