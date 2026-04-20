"""Secure credential management for API keys and secrets."""

import base64
import logging
import os
from typing import Optional

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

logger = logging.getLogger(__name__)


class CredentialManager:
    """Manage secure storage and retrieval of credentials."""
    
    def __init__(self, master_key: Optional[str] = None):
        """Initialize credential manager.
        
        Args:
            master_key: Master encryption key (from environment)
        """
        self.master_key = master_key or os.getenv("MASTER_ENCRYPTION_KEY")
        if not self.master_key:
            logger.warning("No master encryption key provided, using default (INSECURE)")
            self.master_key = "default-key-change-in-production"
        
        self.cipher = self._create_cipher()
    
    def _create_cipher(self) -> Fernet:
        """Create Fernet cipher from master key.
        
        Returns:
            Fernet cipher instance
        """
        # Derive encryption key from master key using PBKDF2
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'phishing-detection-salt',  # In production, use random salt
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self.master_key.encode()))
        return Fernet(key)
    
    def encrypt_credential(self, credential: str) -> str:
        """Encrypt a credential.
        
        Args:
            credential: Plain text credential
            
        Returns:
            Encrypted credential (base64 encoded)
        """
        try:
            encrypted = self.cipher.encrypt(credential.encode())
            return base64.urlsafe_b64encode(encrypted).decode()
        except Exception as e:
            logger.error(f"Error encrypting credential: {e}")
            raise
    
    def decrypt_credential(self, encrypted_credential: str) -> str:
        """Decrypt a credential.
        
        Args:
            encrypted_credential: Encrypted credential (base64 encoded)
            
        Returns:
            Plain text credential
        """
        try:
            encrypted_bytes = base64.urlsafe_b64decode(encrypted_credential.encode())
            decrypted = self.cipher.decrypt(encrypted_bytes)
            return decrypted.decode()
        except Exception as e:
            logger.error(f"Error decrypting credential: {e}")
            raise
    
    def get_api_key(self, key_name: str) -> Optional[str]:
        """Get API key from environment or encrypted storage.
        
        Args:
            key_name: Name of the API key
            
        Returns:
            API key value or None
        """
        # Try to get from environment first
        env_key = os.getenv(key_name)
        if env_key:
            # Check if it's encrypted (starts with 'enc:')
            if env_key.startswith('enc:'):
                try:
                    return self.decrypt_credential(env_key[4:])
                except Exception as e:
                    logger.error(f"Failed to decrypt {key_name}: {e}")
                    return None
            return env_key
        
        logger.warning(f"API key {key_name} not found in environment")
        return None
    
    def store_encrypted_credential(self, key_name: str, credential: str) -> str:
        """Encrypt and format credential for storage.
        
        Args:
            key_name: Name of the credential
            credential: Plain text credential
            
        Returns:
            Encrypted credential with 'enc:' prefix
        """
        encrypted = self.encrypt_credential(credential)
        return f"enc:{encrypted}"
    
    @staticmethod
    def validate_api_key_format(api_key: str) -> bool:
        """Validate API key format.
        
        Args:
            api_key: API key to validate
            
        Returns:
            True if valid format, False otherwise
        """
        if not api_key:
            return False
        
        # API keys should be at least 20 characters
        if len(api_key) < 20:
            return False
        
        # API keys should not contain spaces
        if ' ' in api_key:
            return False
        
        return True
    
    @staticmethod
    def mask_credential(credential: str, visible_chars: int = 4) -> str:
        """Mask credential for logging.
        
        Args:
            credential: Credential to mask
            visible_chars: Number of characters to show at end
            
        Returns:
            Masked credential
        """
        if not credential:
            return "****"
        
        if len(credential) <= visible_chars:
            return "*" * len(credential)
        
        return "*" * (len(credential) - visible_chars) + credential[-visible_chars:]


class SecretRotation:
    """Handle secret rotation for API keys and tokens."""
    
    def __init__(self, credential_manager: CredentialManager):
        """Initialize secret rotation.
        
        Args:
            credential_manager: Credential manager instance
        """
        self.credential_manager = credential_manager
    
    def rotate_api_key(self, old_key: str, new_key: str) -> bool:
        """Rotate API key.
        
        Args:
            old_key: Old API key
            new_key: New API key
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Validate new key format
            if not CredentialManager.validate_api_key_format(new_key):
                logger.error("Invalid new API key format")
                return False
            
            # In production, this would update the key in a secure store
            # For now, log the rotation
            logger.info(f"API key rotated: {CredentialManager.mask_credential(old_key)} -> {CredentialManager.mask_credential(new_key)}")
            
            return True
        except Exception as e:
            logger.error(f"Error rotating API key: {e}")
            return False
    
    def check_key_expiry(self, key_created_at: str, max_age_days: int = 90) -> bool:
        """Check if API key has expired.
        
        Args:
            key_created_at: ISO format timestamp of key creation
            max_age_days: Maximum age in days
            
        Returns:
            True if expired, False otherwise
        """
        from datetime import datetime, timedelta
        
        try:
            created = datetime.fromisoformat(key_created_at)
            age = datetime.utcnow() - created
            
            if age > timedelta(days=max_age_days):
                logger.warning(f"API key expired (age: {age.days} days)")
                return True
            
            return False
        except Exception as e:
            logger.error(f"Error checking key expiry: {e}")
            return False


# Global credential manager instance
_credential_manager: Optional[CredentialManager] = None


def get_credential_manager() -> CredentialManager:
    """Get global credential manager instance.
    
    Returns:
        CredentialManager instance
    """
    global _credential_manager
    if _credential_manager is None:
        _credential_manager = CredentialManager()
    return _credential_manager


def get_secure_api_key(key_name: str) -> Optional[str]:
    """Get API key securely.
    
    Args:
        key_name: Name of the API key
        
    Returns:
        API key value or None
    """
    manager = get_credential_manager()
    return manager.get_api_key(key_name)
