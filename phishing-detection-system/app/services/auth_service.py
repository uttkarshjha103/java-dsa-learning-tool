from datetime import datetime, timedelta
from typing import Optional
from bson import ObjectId
from app.core.config import get_mongodb, get_redis
from app.core.security import (
    hash_password, verify_password, create_access_token,
    create_refresh_token, generate_api_key, hash_api_key
)
from app.models.user import User, UserCreate, UserRole, APIKey


class AuthService:
    def __init__(self):
        db_manager = get_mongodb()
        self.db = db_manager.get_database() if db_manager else None
        self.redis = get_redis()

    async def register_user(self, user_data: UserCreate) -> User:
        """Register a new user"""
        users_collection = self.db.users
        
        # Check if user exists
        existing = await users_collection.find_one({"email": user_data.email})
        if existing:
            raise ValueError("User already exists")
        
        user_doc = {
            "email": user_data.email,
            "full_name": user_data.full_name,
            "password_hash": hash_password(user_data.password),
            "role": user_data.role.value,
            "is_active": True,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "last_login": None
        }
        
        result = await users_collection.insert_one(user_doc)
        user_doc["_id"] = result.inserted_id
        return self._doc_to_user(user_doc)

    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password"""
        users_collection = self.db.users
        user_doc = await users_collection.find_one({"email": email})
        
        if not user_doc or not verify_password(password, user_doc.get("password_hash", "")):
            return None
        
        # Update last login
        await users_collection.update_one(
            {"_id": user_doc["_id"]},
            {"$set": {"last_login": datetime.utcnow()}}
        )
        
        return self._doc_to_user(user_doc)

    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        users_collection = self.db.users
        user_doc = await users_collection.find_one({"_id": ObjectId(user_id)})
        return self._doc_to_user(user_doc) if user_doc else None

    async def create_api_key(self, user_id: str, name: str, expires_in_days: Optional[int] = None) -> str:
        """Create API key for user. Returns the plain key (only shown once)"""
        api_keys_collection = self.db.api_keys
        
        key, key_hash = generate_api_key()
        
        api_key_doc = {
            "user_id": ObjectId(user_id),
            "name": name,
            "key_hash": key_hash,
            "created_at": datetime.utcnow(),
            "last_used": None,
            "is_active": True,
            "expires_at": datetime.utcnow() + timedelta(days=expires_in_days) if expires_in_days else None
        }
        
        await api_keys_collection.insert_one(api_key_doc)
        return key

    async def verify_api_key(self, api_key: str) -> Optional[str]:
        """Verify API key and return user_id"""
        api_keys_collection = self.db.api_keys
        key_hash = hash_api_key(api_key)
        
        api_key_doc = await api_keys_collection.find_one({
            "key_hash": key_hash,
            "is_active": True
        })
        
        if not api_key_doc:
            return None
        
        # Check expiration
        if api_key_doc.get("expires_at") and api_key_doc["expires_at"] < datetime.utcnow():
            return None
        
        # Update last used
        await api_keys_collection.update_one(
            {"_id": api_key_doc["_id"]},
            {"$set": {"last_used": datetime.utcnow()}}
        )
        
        return str(api_key_doc["user_id"])

    async def revoke_api_key(self, user_id: str, key_id: str) -> bool:
        """Revoke an API key"""
        api_keys_collection = self.db.api_keys
        result = await api_keys_collection.update_one(
            {"_id": ObjectId(key_id), "user_id": ObjectId(user_id)},
            {"$set": {"is_active": False}}
        )
        return result.modified_count > 0

    async def add_token_to_blacklist(self, token: str, expires_at: datetime) -> None:
        """Add token to blacklist (for logout)"""
        ttl_seconds = int((expires_at - datetime.utcnow()).total_seconds())
        if ttl_seconds > 0:
            await self.redis.setex(f"blacklist:{token}", ttl_seconds, "1")

    async def is_token_blacklisted(self, token: str) -> bool:
        """Check if token is blacklisted"""
        return await self.redis.exists(f"blacklist:{token}") > 0

    @staticmethod
    def _doc_to_user(doc) -> User:
        """Convert MongoDB document to User model"""
        if not doc:
            return None
        return User(
            _id=str(doc["_id"]),
            email=doc["email"],
            full_name=doc["full_name"],
            role=UserRole(doc["role"]),
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
            is_active=doc.get("is_active", True),
            last_login=doc.get("last_login")
        )
