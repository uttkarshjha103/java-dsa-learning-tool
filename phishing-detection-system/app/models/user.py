from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field
from enum import Enum


class UserRole(str, Enum):
    ADMIN = "admin"
    ANALYST = "analyst"
    USER = "user"


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: UserRole = UserRole.USER


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[UserRole] = None


class User(UserBase):
    id: str = Field(alias="_id")
    created_at: datetime
    updated_at: datetime
    is_active: bool = True
    last_login: Optional[datetime] = None

    class Config:
        populate_by_name = True


class APIKey(BaseModel):
    id: str = Field(alias="_id")
    user_id: str
    name: str
    key_hash: str
    created_at: datetime
    last_used: Optional[datetime] = None
    is_active: bool = True
    expires_at: Optional[datetime] = None

    class Config:
        populate_by_name = True


class TokenData(BaseModel):
    user_id: str
    email: str
    role: UserRole
    exp: datetime
    
    @property
    def sub(self) -> str:
        """Alias for user_id for JWT compatibility."""
        return self.user_id
