import pytest
from datetime import datetime, timedelta
from app.core.security import (
    hash_password, verify_password, create_access_token,
    create_refresh_token, verify_token, generate_api_key, hash_api_key
)
from app.models.user import UserRole, TokenData


class TestPasswordHashing:
    def test_hash_password(self):
        password = "test_password_123"
        hashed = hash_password(password)
        assert hashed != password
        assert len(hashed) > 0

    def test_verify_password_correct(self):
        password = "test_password_123"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        password = "test_password_123"
        wrong_password = "wrong_password"
        hashed = hash_password(password)
        assert verify_password(wrong_password, hashed) is False

    def test_different_hashes_same_password(self):
        password = "test_password_123"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        assert hash1 != hash2
        assert verify_password(password, hash1) is True
        assert verify_password(password, hash2) is True


class TestTokenGeneration:
    def test_create_access_token(self):
        user_id = "user_123"
        email = "test@example.com"
        role = UserRole.USER
        
        token = create_access_token(user_id, email, role)
        assert token is not None
        assert len(token) > 0

    def test_create_refresh_token(self):
        user_id = "user_123"
        token = create_refresh_token(user_id)
        assert token is not None
        assert len(token) > 0

    def test_verify_valid_access_token(self):
        user_id = "user_123"
        email = "test@example.com"
        role = UserRole.ANALYST
        
        token = create_access_token(user_id, email, role)
        token_data = verify_token(token)
        
        assert token_data is not None
        assert token_data.user_id == user_id
        assert token_data.email == email
        assert token_data.role == role

    def test_verify_invalid_token(self):
        invalid_token = "invalid.token.here"
        token_data = verify_token(invalid_token)
        assert token_data is None

    def test_verify_expired_token(self):
        user_id = "user_123"
        email = "test@example.com"
        role = UserRole.USER
        
        # Create token that expires immediately
        expires_delta = timedelta(seconds=-1)
        token = create_access_token(user_id, email, role, expires_delta)
        
        # Token should be expired
        token_data = verify_token(token)
        assert token_data is None

    def test_token_contains_correct_data(self):
        user_id = "user_456"
        email = "analyst@example.com"
        role = UserRole.ADMIN
        
        token = create_access_token(user_id, email, role)
        token_data = verify_token(token)
        
        assert token_data.user_id == user_id
        assert token_data.email == email
        assert token_data.role == role
        assert token_data.exp is not None


class TestAPIKeyGeneration:
    def test_generate_api_key(self):
        key, key_hash = generate_api_key()
        assert key is not None
        assert key_hash is not None
        assert len(key) > 0
        assert len(key_hash) > 0
        assert key != key_hash

    def test_api_key_uniqueness(self):
        key1, hash1 = generate_api_key()
        key2, hash2 = generate_api_key()
        
        assert key1 != key2
        assert hash1 != hash2

    def test_hash_api_key(self):
        key = "test_api_key_123"
        hash1 = hash_api_key(key)
        hash2 = hash_api_key(key)
        
        assert hash1 == hash2
        assert hash1 != key

    def test_api_key_hash_consistency(self):
        key, generated_hash = generate_api_key()
        computed_hash = hash_api_key(key)
        
        assert generated_hash == computed_hash


class TestTokenData:
    def test_token_data_creation(self):
        user_id = "user_789"
        email = "user@example.com"
        role = UserRole.USER
        exp = datetime.utcnow() + timedelta(hours=1)
        
        token_data = TokenData(
            user_id=user_id,
            email=email,
            role=role,
            exp=exp
        )
        
        assert token_data.user_id == user_id
        assert token_data.email == email
        assert token_data.role == role
        assert token_data.exp == exp

    def test_token_data_role_validation(self):
        user_id = "user_789"
        email = "user@example.com"
        
        for role in UserRole:
            token_data = TokenData(
                user_id=user_id,
                email=email,
                role=role,
                exp=datetime.utcnow()
            )
            assert token_data.role == role
